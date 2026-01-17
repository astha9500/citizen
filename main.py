#!/usr/bin/env python3
"""
MAIN.PY - Complete Real-Time Policy Impact Pipeline with Groq Llama 3.8B

Pipeline Flow:
1. User enters natural language policies
2. Groq LLM converts to JSON in real-time
3. LSTM generates baseline AQI forecast
4. Impact analysis (5 steps)
5. Results with modified predictions

All in one file - ready for Flask integration
"""

import os
import sys
import json
import numpy as np
import pandas as pd
import torch
import joblib
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Initialize environment
load_dotenv()
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY')
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Add modules to path
sys.path.append(os.path.dirname(__file__))

try:
    from groq import Groq
    from modules.policy_impact_engine import generate_modified_predictions, print_impact_report
    from modules.logger_config import setup_app_logger
except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("Install: pip install groq")
    sys.exit(1)

logger = setup_app_logger("MainPipeline")

# ============================================================================
# JSON VALIDATION & SANITIZATION
# ============================================================================

def validate_and_sanitize_json(groq_json_str):
    """
    Validate Groq JSON output and convert all numpy types to native Python types.
    
    This ensures the JSON is:
    1. Valid JSON syntax
    2. Contains no numpy/torch types
    3. Ready for Flask serialization
    """
    try:
        # Parse JSON
        data = json.loads(groq_json_str)
        
        # Recursively convert numpy types to native Python types
        def convert_types(obj):
            if isinstance(obj, dict):
                return {k: convert_types(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_types(item) for item in obj]
            elif isinstance(obj, (np.integer, np.floating)):
                # Convert numpy types to Python native types
                return obj.item()
            elif isinstance(obj, (np.ndarray, torch.Tensor)):
                # Convert arrays to lists
                return obj.tolist()
            else:
                return obj
        
        clean_data = convert_types(data)
        
        # Validate required fields
        if "policies" not in clean_data:
            logger.error("❌ Groq JSON missing 'policies' field")
            return None
        
        # Verify policies is a list
        if not isinstance(clean_data["policies"], list):
            logger.error("❌ 'policies' field is not a list")
            return None
        
        # Verify each policy has required fields
        for policy in clean_data["policies"]:
            required = ["id", "type", "intensity", "reductions"]
            if not all(k in policy for k in required):
                logger.error(f"❌ Policy missing required fields: {policy}")
                return None
        
        logger.debug(f"✅ JSON validated successfully: {len(clean_data['policies'])} policies")
        return clean_data
        
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON from Groq: {e}")
        return None
    except Exception as e:
        logger.error(f"❌ Error validating JSON: {e}")
        return None

# ============================================================================
# CONFIGURATION
# ============================================================================

WINDOW_SIZE = 40
FORECAST_STEPS = 24
FEATURES = ['pm25', 'pm10', 'o3', 'no2', 'so2', 'aqi', 'hour', 'day_of_week', 'location_encoded']
TARGET_NAMES = ["pm25", "pm10", "o3", "no2", "so2"]

# Station Dictionary for Localized Analysis
STATIONS = {
    "1": {"name": "Mandir Marg", "lat": 28.6328, "lon": 77.2011, "desc": "Residential/School Zone"},
    "2": {"name": "Anand Vihar", "lat": 28.6476, "lon": 77.3158, "desc": "Industrial/Border Area"},
    "3": {"name": "RK Puram", "lat": 28.5653, "lon": 77.1862, "desc": "Residential Area"}
}

# ============================================================================
# LSTM MODEL ARCHITECTURE
# ============================================================================

class MultiStepLSTM(torch.nn.Module):
    def __init__(self, input_dim, hidden_dim, forecast_steps, target_dim):
        super().__init__()
        self.lstm = torch.nn.LSTM(input_dim, hidden_dim, num_layers=2, batch_first=True, dropout=0.2)
        self.fc = torch.nn.Linear(hidden_dim, forecast_steps * target_dim)
        self.forecast_steps = forecast_steps
        self.target_dim = target_dim
    
    def forward(self, x):
        _, (hn, _) = self.lstm(x)
        out = self.fc(hn[-1])
        return out.view(-1, self.forecast_steps, self.target_dim)

# ============================================================================
# INDIAN NAQI CALCULATOR
# ============================================================================

def get_indian_aqi(pm25, pm10):
    """Calculate Indian National AQI using CPCB breakpoints"""
    def calc_pm25(c):
        if c <= 30: return c * 50 / 30
        if c <= 60: return 50 + (c - 30) * 50 / 30
        if c <= 90: return 100 + (c - 60) * 100 / 30
        if c <= 120: return 200 + (c - 90) * 100 / 30
        if c <= 250: return 300 + (c - 120) * 100 / 130
        return min(500, 400 + (c - 250) * 100 / 130)
    
    def calc_pm10(c):
        if c <= 50: return c
        if c <= 100: return c
        if c <= 250: return 100 + (c - 100) * 100 / 150
        if c <= 350: return 200 + (c - 250)
        if c <= 430: return 300 + (c - 350) * 100 / 80
        return min(500, 400 + (c - 430) * 100 / 80)
    
    return max(calc_pm25(pm25), calc_pm10(pm10))

# ============================================================================
# GROQ LLM INTEGRATION - Step 1: NLP to JSON Policy
# ============================================================================

def nlp_to_json_policies_groq(user_input: str) -> dict:
    """
    Use Groq LLaM 3.8b to convert natural language to JSON policies
    Real-time, streaming processing
    
    Supports MULTIPLE comma-separated policies:
    "reduce traffic by 30%, ban construction, lockdown"
    """
    logger.info(f"\n{'='*80}")
    logger.info("STEP 1: Natural Language → JSON Policies (Using Groq LLaM 3.8b)")
    logger.info(f"{'='*80}")
    logger.info(f"User Input: '{user_input}'")
    
    if not GROQ_API_KEY:
        logger.error("❌ GROQ_API_KEY not set in .env file")
        return {"policies": [], "error": "API key missing"}
    
    # Split by comma for multiple policies
    individual_policies = [p.strip() for p in user_input.split(',')]
    logger.info(f"🔄 Processing {len(individual_policies)} policy/policies...")
    
    all_policies = []
    client = Groq(api_key=GROQ_API_KEY)
    
    system_prompt = """You are an environmental policy expert. Convert natural language policy 
descriptions into structured JSON format.

Available policy types and their per-pollutant reductions:
{
  "transport": {"pm25": 0.20, "pm10": 0.18, "o3": 0.05, "no2": 0.35, "so2": 0.10},
  "industrial": {"pm25": 0.25, "pm10": 0.30, "o3": 0.10, "no2": 0.15, "so2": 0.40},
  "construction": {"pm25": 0.35, "pm10": 0.40, "o3": 0.02, "no2": 0.05, "so2": 0.05},
  "power": {"pm25": 0.15, "pm10": 0.12, "o3": 0.08, "no2": 0.25, "so2": 0.50},
  "agricultural": {"pm25": 0.30, "pm10": 0.35, "o3": 0.05, "no2": 0.10, "so2": 0.15},
  "vehicle_restriction": {"pm25": 0.15, "pm10": 0.12, "o3": 0.08, "no2": 0.30, "so2": 0.08},
  "lockdown": {"pm25": 0.45, "pm10": 0.40, "o3": 0.15, "no2": 0.50, "so2": 0.35}
}

Extract the policy mentioned. For this policy:
- Identify the policy type (choose the best match from the list above)
- Extract intensity as decimal (0.0-1.0). If not specified, default to 1.0
- Apply intensity to base reductions: final_reduction = base_reduction * intensity

Return ONLY valid JSON with this structure (single policy):
{
  "policies": [
    {
      "id": "policy_type_1",
      "type": "policy_type",
      "intensity": 0.3,
      "description": "What this policy does",
      "reductions": {"pm25": 0.06, "pm10": 0.054, "o3": 0.015, "no2": 0.105, "so2": 0.03}
    }
  ]
}

Do not include any other text, just the JSON."""
    
    try:
        for policy_input in individual_policies:
            if not policy_input.strip():
                continue
                
            logger.info(f"\n  Processing: '{policy_input}'")
            logger.info("  🔄 Calling Groq API...")
            
            message = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                max_tokens=1024,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": policy_input}
                ]
            )
            
            response_text = message.choices[0].message.content.strip()
            
            # Parse JSON response with validation
            try:
                parsed = json.loads(response_text)
                # VALIDATE JSON OUTPUT FROM GROQ
                validated = validate_and_sanitize_json(json.dumps(parsed))
                if validated and validated.get('policies'):
                    all_policies.extend(validated['policies'])
                    logger.info(f"  ✓ Extracted: {validated['policies'][0]['type'].upper()} @ {validated['policies'][0]['intensity']:.0%}")
                else:
                    logger.warning(f"  ⚠️  JSON validation failed")
            except json.JSONDecodeError:
                # Try to extract JSON from response
                import re
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    try:
                        parsed = json.loads(json_match.group())
                        # VALIDATE EXTRACTED JSON
                        validated = validate_and_sanitize_json(json.dumps(parsed))
                        if validated and validated.get('policies'):
                            all_policies.extend(validated['policies'])
                            logger.info(f"  ✓ Extracted: {validated['policies'][0]['type'].upper()} @ {validated['policies'][0]['intensity']:.0%}")
                        else:
                            logger.warning(f"  ⚠️  JSON validation failed after extraction")
                    except json.JSONDecodeError as je:
                        logger.warning(f"  ⚠️  Failed to parse extracted JSON: {je}")
                else:
                    logger.warning(f"  ⚠️  Failed to find JSON in response")
        
        logger.info(f"\n✓ Step 1 Complete: {len(all_policies)} total policies extracted")
        
        return {"policies": all_policies}
    
    except Exception as e:
        logger.error(f"❌ Groq API Error: {e}")
        return {"policies": [], "error": str(e)}

# ============================================================================
# DATA PROCESSING - Get Baseline AQI
# ============================================================================

def fetch_and_process(lat, lon, location_name):
    """
    Fetch live AQI data from OpenWeather and prepare for LSTM
    Returns processed DataFrame ready for model input
    """
    logger.info(f"\n📡 Fetching OpenWeather data for {location_name}...")
    
    try:
        import requests
        
        url = f"http://api.openweathermap.org/data/2.5/air_pollution/history?lat={lat}&lon={lon}&start={int((datetime.now() - timedelta(days=7)).timestamp())}&end={int(datetime.now().timestamp())}&appid={OPENWEATHER_API_KEY}"
        
        res = requests.get(url).json()
        
        if 'list' not in res:
            logger.warning(f"⚠️  API returned: {res}")
            logger.info("💡 Using synthetic baseline for demo...")
            # Generate synthetic baseline for demo
            now = datetime.now()
            baseline = np.random.normal(250, 30, WINDOW_SIZE)
            return {
                'datetime': [now - timedelta(hours=3*i) for i in range(WINDOW_SIZE)],
                'pm25': baseline,
                'pm10': baseline * 1.4,
                'o3': baseline * 0.2,
                'no2': baseline * 0.15,
                'so2': baseline * 0.08,
                'aqi': baseline
            }
        
        rows = [
            {
                'datetime': datetime.fromtimestamp(e['dt']),
                'aqi': e['main']['aqi'],
                'no2': e['components']['no2'],
                'o3': e['components']['o3'],
                'so2': e['components']['so2'],
                'pm25': e['components']['pm2_5'],
                'pm10': e['components']['pm10']
            } for e in res['list']
        ]
        
        df = pd.DataFrame(rows).set_index('datetime').resample('3H').mean().interpolate().ffill().bfill()
        logger.info(f"✓ Fetched {len(df)} data points")
        return df.tail(WINDOW_SIZE).reset_index()
    
    except Exception as e:
        logger.warning(f"⚠️  Data fetch failed ({e}). Using synthetic baseline...")
        # Fallback: synthetic data
        now = datetime.now()
        baseline = np.random.normal(250, 30, WINDOW_SIZE)
        return pd.DataFrame({
            'datetime': [now - timedelta(hours=3*i) for i in range(WINDOW_SIZE)],
            'pm25': baseline,
            'pm10': baseline * 1.4,
            'o3': baseline * 0.2,
            'no2': baseline * 0.15,
            'so2': baseline * 0.08,
            'aqi': baseline
        })

# ============================================================================
# MAIN PIPELINE - All 5 Steps
# ============================================================================

def run_policy_pipeline(user_policy_input, location_name="Mandir Marg", lat=28.6328, lon=77.2011):
    """
    Complete 5-step pipeline:
    1. NLP → JSON (using Groq)
    2. JSON → Impact Matrix
    3. Detect Trends & Estimate Changes
    4. Modify Predictions
    5. Generate Summary
    
    Returns: (results_dataframe, summary_dict, json_policies)
    """
    
    logger.info("\n\n" + "="*80)
    logger.info("STARTING COMPLETE POLICY IMPACT PIPELINE")
    logger.info("="*80)
    
    try:
        # ====== STEP 1: NLP to JSON ======
        json_policies = nlp_to_json_policies_groq(user_policy_input)
        
        if not json_policies.get('policies'):
            logger.error("❌ No policies extracted from user input")
            return None, {"error": "No policies extracted"}, json_policies
        
        # ====== LOAD MODEL & SCALERS ======
        logger.info("\n📦 Loading LSTM model and scalers...")
        try:
            model = MultiStepLSTM(len(FEATURES), 128, FORECAST_STEPS, len(TARGET_NAMES)).to(DEVICE)
            model.load_state_dict(torch.load('models/aqi_3day_forecast.pth', map_location=DEVICE))
            model.eval()
            
            f_scaler = joblib.load('models/f_scaler.pkl')
            t_scaler = joblib.load('models/t_scaler.pkl')
            le = joblib.load('models/loc_encoder.pkl')
            logger.info("✓ Model loaded successfully")
        except Exception as e:
            logger.warning(f"⚠️  Model loading failed ({e}). Using synthetic predictions...")
            model = None
            f_scaler = None
            t_scaler = None
            le = None
        
        # ====== FETCH DATA & GENERATE BASELINE ======
        logger.info("\n📊 Generating baseline AQI forecast...")
        recent_df = fetch_and_process(lat, lon, location_name)
        
        if model and f_scaler and t_scaler and le:
            recent_df['location_encoded'] = le.transform([location_name] * len(recent_df))
            recent_df['hour'] = recent_df['datetime'].dt.hour
            recent_df['day_of_week'] = recent_df['datetime'].dt.dayofweek
            
            # Run LSTM inference
            input_scaled = f_scaler.transform(recent_df[FEATURES])
            input_tensor = torch.tensor(input_scaled, dtype=torch.float32).unsqueeze(0).to(DEVICE)
            
            with torch.no_grad():
                preds_scaled = model(input_tensor)
                preds = t_scaler.inverse_transform(preds_scaled.cpu().numpy()[0])
        else:
            # Synthetic predictions
            preds = np.random.normal(
                [200, 280, 15, 40, 10],
                [30, 40, 5, 8, 3],
                (FORECAST_STEPS, len(TARGET_NAMES))
            )
        
        # Calculate baseline AQI
        now = datetime.now()
        forecast_dates = [now + timedelta(hours=(i+1)*3) for i in range(FORECAST_STEPS)]
        baseline_aqi = np.array([get_indian_aqi(p[0], p[1]) for p in preds])
        
        logger.info(f"✓ Baseline forecast generated ({len(baseline_aqi)} steps)")
        logger.info(f"  Mean AQI: {np.mean(baseline_aqi):.1f} | Max: {np.max(baseline_aqi):.1f}")
        
        # ====== STEPS 2-5: Impact Analysis ======
        logger.info(f"\n{'='*80}")
        logger.info("STEPS 2-5: Impact Analysis & Modified Predictions")
        logger.info(f"{'='*80}")
        
        results_df, summary = generate_modified_predictions(
            baseline_aqi=baseline_aqi,
            policies=json_policies,
            forecast_dates=forecast_dates,
            pollutant_predictions=preds
        )
        
        # ====== SAVE RESULTS ======
        logger.info(f"\n💾 Saving results...")
        results_json = {
            "metadata": {
                "location": location_name,
                "timestamp": datetime.now().isoformat(),
                "user_input": user_policy_input,
                "policies_extracted": json_policies
            },
            "results": results_df.to_dict(orient='records'),
            "summary": summary
        }
        
        with open('logs/api_resting_state.json', 'w') as f:
            json.dump(results_json, f, indent=4, default=str)
        
        logger.info("✓ Results saved to logs/api_resting_state.json")
        
        logger.info(f"\n{'='*80}")
        logger.info("PIPELINE COMPLETE ✅")
        logger.info(f"{'='*80}\n")
        
        return results_df, summary, json_policies
    
    except Exception as e:
        logger.error(f"❌ Pipeline Error: {e}", exc_info=True)
        return None, {"error": str(e)}, None

# ============================================================================
# DISPLAY RESULTS
# ============================================================================

def print_results(results_df, summary, location_name):
    """Pretty-print pipeline results with all three impact levels"""
    if results_df is None:
        print(f"\n❌ Error: {summary.get('error', 'Unknown error')}\n")
        return
    
    print("\n" + "="*120)
    print(f"COMPREHENSIVE POLICY IMPACT REPORT: {location_name}")
    print("="*120)
    print(results_df.to_string(index=False))
    print("="*120)
    
    baseline_aqi = summary.get('baseline_mean_aqi', 0)
    expected = summary.get('expected_impact', {})
    combined = summary.get('combined_impact', {})
    best_case = summary.get('best_case_impact', {})
    per_policy = summary.get('per_policy_impacts', {})
    
    print(f"\n📊 BASELINE:")
    print(f"  Mean AQI:                   {baseline_aqi:.1f}")
    print(f"  Trend:                      {summary.get('baseline_trend', 'N/A')}")
    
    print(f"\n📈 PER-POLICY IMPACTS:")
    for policy_id, impact_data in per_policy.items():
        print(f"  {impact_data.get('type', policy_id).upper()}:")
        print(f"    Improvement:            {impact_data.get('expected_improvement_points', 0):.1f} points ({impact_data.get('expected_improvement_percent', 0):.1f}%)")
        print(f"    Final AQI:              {impact_data.get('expected_final_aqi', 0):.1f}")
    
    print(f"\n💡 EXPECTED IMPACT (Average of all policies):")
    print(f"  Improvement:                {expected.get('improvement_points', 0):.1f} points ({expected.get('improvement_percent', 0):.1f}%)")
    print(f"  Final AQI:                  {expected.get('final_aqi', 0):.1f}")
    
    print(f"\n💪 COMBINED IMPACT (All policies working together):")
    print(f"  Improvement:                {combined.get('improvement_points', 0):.1f} points ({combined.get('improvement_percent', 0):.1f}%)")
    print(f"  Final AQI:                  {combined.get('final_aqi', 0):.1f}")
    
    print(f"\n🎯 BEST-CASE IMPACT (Perfect execution):")
    print(f"  Best Policy:                {best_case.get('policy', 'N/A')}")
    print(f"  Improvement:                {best_case.get('improvement_points', 0):.1f} points ({best_case.get('improvement_percent', 0):.1f}%)")
    print(f"  Final AQI:                  {best_case.get('final_aqi', 0):.1f}")
    
    print(f"\n📋 SUMMARY:")
    print(f"  Total Policies:             {summary.get('total_policies', 0)}")
    print(f"  Best Policy:                {summary.get('best_policy', 'N/A')}")
    print(f"  Worst Policy:               {summary.get('worst_policy', 'N/A')}")
    print(f"  Trend Change:               {summary.get('baseline_trend', 'N/A')} → {summary.get('combined_trend', 'N/A')}")
    print("="*120 + "\n")

# ============================================================================
# ENTRY POINT - Interactive Mode
# ============================================================================

def main_interactive():
    """Interactive mode: select area and enter policies"""
    
    print("\n" + "="*80)
    print("   🌍 AQI POLICY IMPACT ANALYZER - Powered by Groq LLaM 3.8b")
    print("="*80)
    
    for key, val in STATIONS.items():
        print(f"{key}. {val['name']} ({val['desc']})")
    
    choice = input("\nSelect area (1-3) [Default 1]: ").strip() or "1"
    selected = STATIONS.get(choice, STATIONS["1"])
    
    location_name = selected["name"]
    lat, lon = selected["lat"], selected["lon"]
    
    print(f"\n✓ Selected: {location_name}\n")
    
    # Get policy input
    print("="*80)
    print("ENTER YOUR POLICY DESCRIPTION")
    print("="*80)
    print("Examples:")
    print("  • 'reduce car traffic by 30%'")
    print("  • 'ban construction and restrict coal power'")
    print("  • 'implement full lockdown'")
    print()
    
    policy_input = input("Your policy: ").strip()
    
    if not policy_input:
        policy_input = "reduce car traffic by 20% and ban construction"
        print(f"Using default: '{policy_input}'")
    
    # Run pipeline
    results_df, summary, policies = run_policy_pipeline(
        policy_input,
        location_name=location_name,
        lat=lat,
        lon=lon
    )
    
    # Display results
    print_results(results_df, summary, location_name)
    
    # Return for programmatic use
    return results_df, summary, policies

# ============================================================================
# FUNCTION API - For Flask Integration
# ============================================================================

def get_policy_impact(user_policy_input: str, location_name: str = "Mandir Marg", 
                     lat: float = 28.6328, lon: float = 77.2011) -> dict:
    """
    API function for Flask integration
    
    Args:
        user_policy_input: Natural language policy description(s)
                          - Single: "reduce car traffic by 30%"
                          - Multiple: "reduce traffic by 30%, ban construction, lockdown"
        location_name: Location name
        lat, lon: Coordinates
    
    Returns:
        {
            "success": bool,
            "results": DataFrame as dict,
            "summary": {
                "baseline_mean_aqi": float,
                "per_policy_impacts": {policy_id: {impact_data}},
                "expected_impact": {improvement_points, improvement_percent, final_aqi},
                "combined_impact": {improvement_points, improvement_percent, final_aqi},
                "best_case_impact": {policy, improvement_points, improvement_percent, final_aqi}
            },
            "policies": Extracted policies,
            "error": Error message (if any)
        }
    """
    results_df, summary, policies = run_policy_pipeline(
        user_policy_input,
        location_name=location_name,
        lat=lat,
        lon=lon
    )
    
    if results_df is None:
        return {
            "success": False,
            "error": summary.get("error", "Unknown error"),
            "results": None,
            "summary": None,
            "policies": None
        }
    
    # SANITIZE ALL NUMPY TYPES BEFORE RETURNING
    def sanitize_for_json(obj):
        """Convert all numpy/torch types to native Python types"""
        if isinstance(obj, dict):
            return {k: sanitize_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [sanitize_for_json(item) for item in obj]
        elif isinstance(obj, (np.integer, np.floating)):
            return float(obj)
        elif isinstance(obj, (np.ndarray, torch.Tensor)):
            return obj.tolist()
        elif isinstance(obj, pd.Timestamp):
            return str(obj)
        else:
            return obj
    
    # Sanitize results and summary
    sanitized_results = [sanitize_for_json(rec) for rec in results_df.to_dict(orient='records')]
    sanitized_summary = sanitize_for_json(summary)
    sanitized_policies = sanitize_for_json(policies)
    
    return {
        "success": True,
        "results": sanitized_results,
        "summary": sanitized_summary,
        "policies": sanitized_policies,
        "error": None
    }

# ============================================================================
# SCRIPT EXECUTION
# ============================================================================

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Command-line mode: python main.py "policy input"
        policy_input = " ".join(sys.argv[1:])
        results_df, summary, policies = run_policy_pipeline(policy_input)
        print_results(results_df, summary, "Mandir Marg")
    else:
        # Interactive mode
        main_interactive()
