import torch
import pandas as pd
import numpy as np
import joblib
import requests
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
import sys
import json

# --- 1. CONFIGURATION & AREA SELECTION ---
load_dotenv()
API_KEY = os.getenv('OPENWEATHER_API_KEY')
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Add modules folder to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'modules'))

# Station Dictionary for Localized Analysis
STATIONS = {
    "1": {"name": "Mandir Marg", "lat": 28.6328, "lon": 77.2011, "desc": "Residential/School Zone"},
    "2": {"name": "Anand Vihar", "lat": 28.6476, "lon": 77.3158, "desc": "Industrial/Border Area"},
    "3": {"name": "RK Puram", "lat": 28.5653, "lon": 77.1862, "desc": "Residential Area"}
}

print("\n" + "="*40)
print("   AQI PREDICTOR & POLICY ENGINE")
print("="*40)
for key, val in STATIONS.items():
    print(f"{key}. {val['name']} ({val['desc']})")

choice = input("\nSelect area for analysis (1-3) [Default 1]: ") or "1"
SELECTED = STATIONS.get(choice, STATIONS["1"])

LOCATION_NAME = SELECTED["name"]
LAT, LON = SELECTED["lat"], SELECTED["lon"]

try:
    from modules.policy_engine import simulate_impact
    from modules.logger_config import setup_app_logger
    from modules.policy_converter import nlp_to_json_policy
    from modules.policy_impact_engine import (
        compute_policy_impact_matrix,
        estimate_aqi_change_per_policy,
        generate_modified_predictions,
        print_impact_report
    )
    logger = setup_app_logger("Predictor")
except ImportError as e:
    print(f"Error: {e}")
    print("Ensure 'modules' folder exists with required files")

# Constants
WINDOW_SIZE = 40
FORECAST_STEPS = 24
FEATURES = ['pm25', 'pm10', 'o3', 'no2', 'so2', 'aqi', 'hour', 'day_of_week', 'location_encoded']
TARGET_NAMES = ["pm25", "pm10", "o3", "no2", "so2"]

# --- 2. INDIAN NAQI CALCULATOR ---
def get_indian_aqi(pm25, pm10):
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

# --- 3. MODEL ARCHITECTURE ---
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

# --- 4. DATA PROCESSING ---
def fetch_and_process(lat, lon):
    logger.info(f"Fetching live data for {LOCATION_NAME}...")
    url = f"http://api.openweathermap.org/data/2.5/air_pollution/history?lat={lat}&lon={lon}&start={int((datetime.now() - timedelta(days=7)).timestamp())}&end={int(datetime.now().timestamp())}&appid={API_KEY}"
    res = requests.get(url).json()
    if 'list' not in res: raise Exception(f"API Error: {res}")
    rows = [{'datetime': datetime.fromtimestamp(e['dt']), 'aqi': e['main']['aqi'], 'no2': e['components']['no2'], 'o3': e['components']['o3'], 'so2': e['components']['so2'], 'pm25': e['components']['pm2_5'], 'pm10': e['components']['pm10']} for e in res['list']]
    df = pd.DataFrame(rows).set_index('datetime').resample('3H').mean().interpolate().ffill().bfill()
    return df.tail(WINDOW_SIZE).reset_index()

# --- 5. EXECUTION: NEW POLICY PIPELINE ---
try:
    logger.info("=" * 80)
    logger.info("INITIATING NEW LLM-BASED POLICY PIPELINE")
    logger.info("=" * 80)
    
    # Load model and scalers
    logger.info("Loading model artifacts...")
    model = MultiStepLSTM(len(FEATURES), 128, FORECAST_STEPS, len(TARGET_NAMES)).to(DEVICE)
    model.load_state_dict(torch.load('models/aqi_3day_forecast.pth', map_location=DEVICE))
    model.eval()

    f_scaler = joblib.load('models/f_scaler.pkl')
    t_scaler = joblib.load('models/t_scaler.pkl')
    le = joblib.load('models/loc_encoder.pkl')

    # Fetch and prepare data
    logger.info(f"Fetching OpenWeather data for {LOCATION_NAME}...")
    recent_df = fetch_and_process(LAT, LON)
    recent_df['location_encoded'] = le.transform([LOCATION_NAME] * WINDOW_SIZE)
    recent_df['hour'] = recent_df['datetime'].dt.hour
    recent_df['day_of_week'] = recent_df['datetime'].dt.dayofweek

    # Generate baseline AQI forecast
    logger.info("Generating baseline AQI forecast...")
    input_scaled = f_scaler.transform(recent_df[FEATURES])
    input_tensor = torch.tensor(input_scaled, dtype=torch.float32).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        preds_scaled = model(input_tensor)
        preds = t_scaler.inverse_transform(preds_scaled.cpu().numpy()[0])

    now = recent_df['datetime'].iloc[-1]
    forecast_dates = [now + timedelta(hours=(i+1)*3) for i in range(FORECAST_STEPS)]
    baseline_aqi = np.array([get_indian_aqi(p[0], p[1]) for p in preds])
    
    logger.info(f"\n✓ Baseline forecast generated ({len(baseline_aqi)} steps)")
    logger.info(f"  Mean AQI: {np.mean(baseline_aqi):.1f} | Max: {np.max(baseline_aqi):.1f}")

    # --- STEP 1: USER INPUT → LLM → JSON POLICY ---
    print("\n" + "="*80)
    print("POLICY INPUT (Natural Language)")
    print("="*80)
    user_policy_input = input("Describe your desired air quality policy (e.g., 'reduce car traffic by 30%'): ").strip()
    
    if not user_policy_input:
        user_policy_input = "reduce car traffic by 20% and restrict construction"
        logger.info(f"Using default policy: '{user_policy_input}'")
    
    # Convert NLP to JSON policies
    json_policies = nlp_to_json_policy(user_policy_input)
    
    # --- STEP 2: JSON POLICIES → IMPACT MATRIX ---
    # (This happens inside generate_modified_predictions)
    
    # --- STEP 3, 4, 5: TRENDS + MODIFIED PREDICTIONS + SUMMARY ---
    logger.info("\nGenerating policy impact analysis...")
    results_df, impact_summary = generate_modified_predictions(
        baseline_aqi=baseline_aqi,
        policies=json_policies,
        forecast_dates=forecast_dates,
        pollutant_predictions=preds
    )

    # Display comprehensive report
    print_impact_report(results_df, impact_summary, LOCATION_NAME)

    # --- SAVE RESULTS ---
    with open('logs/api_resting_state.json', 'w') as f:
        json.dump({
            "metadata": {
                "location": LOCATION_NAME,
                "timestamp": datetime.now().isoformat(),
                "user_input": user_policy_input,
                "policies_extracted": json_policies
            },
            "results": results_df.to_dict(orient='records'),
            "summary": impact_summary
        }, f, indent=4)
    
    logger.info(f"\n✓ Report saved to logs/api_resting_state.json")

    # --- OPTIONAL: VISUALIZATION ---
    plt.style.use('seaborn-v0_8-darkgrid')
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 10))
    
    # Plot 1: Baseline vs Combined Policy
    ax1.plot(forecast_dates, results_df['Baseline_AQI'], 'r--', label='Baseline (No Action)', linewidth=2, marker='o')
    if 'Combined_Policy_AQI' in results_df.columns:
        ax1.plot(forecast_dates, results_df['Combined_Policy_AQI'], 'g-', label='With Policies', linewidth=2.5, marker='s')
    ax1.axhline(y=100, color='yellow', linestyle=':', alpha=0.5, label='Good (100)')
    ax1.axhline(y=200, color='orange', linestyle=':', alpha=0.5, label='Unhealthy (200)')
    ax1.axhline(y=300, color='red', linestyle=':', alpha=0.5, label='Severe (300)')
    ax1.fill_between(forecast_dates, results_df['Baseline_AQI'], results_df.get('Combined_Policy_AQI', results_df['Baseline_AQI']), 
                      color='green', alpha=0.15, label='Potential Improvement')
    ax1.set_ylabel('Indian NAQI')
    ax1.set_title(f'{LOCATION_NAME}: 72-Hour AQI Forecast - Baseline vs Policy Impact')
    ax1.legend(loc='upper right')
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Individual policy impacts
    for col in results_df.columns:
        if col.startswith('Policy_') and col != 'Combined_Policy_AQI':
            ax2.plot(forecast_dates, results_df[col], 'o-', label=col.replace('Policy_', ''), alpha=0.7)
    
    ax2.plot(forecast_dates, results_df['Baseline_AQI'], 'r--', label='Baseline', linewidth=2, alpha=0.5)
    ax2.set_ylabel('Indian NAQI')
    ax2.set_xlabel('Forecast Time')
    ax2.set_title('Individual Policy Impacts on AQI')
    ax2.legend(loc='upper right')
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()

    logger.info(f"\n{'='*80}")
    logger.info("PIPELINE COMPLETE")
    logger.info(f"{'='*80}")

except Exception as e:
    logger.error(f"Execution failed: {e}", exc_info=True)
    import traceback
    traceback.print_exc()