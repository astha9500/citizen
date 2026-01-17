"""
Policy Impact Engine
Converts JSON policies into per-pollutant impact estimates and modified predictions
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any
from modules.logger_config import setup_app_logger

log = setup_app_logger("ImpactEngine")

def compute_policy_impact_matrix(policies: Dict[str, Any], pollutant_names: List[str]) -> Dict[str, np.ndarray]:
    """
    Step 2: JSON POLICIES → Impact per Pollutant
    
    Creates a combined impact matrix showing how each policy (and combinations) 
    affect each pollutant.
    
    Returns:
    {
        "transport": {"pm25": 0.20, "pm10": 0.18, ...},
        "industrial": {...},
        "combined": {...}  # Max reduction per pollutant across all policies
    }
    """
    log.info("=" * 60)
    log.info("STEP 2: JSON Policies → Impact Matrix per Pollutant")
    log.info("=" * 60)
    
    impact_matrix = {}
    all_pollutants = {p: [] for p in pollutant_names}
    
    # Individual policy impacts
    for policy in policies.get("policies", []):
        policy_id = policy["id"]
        reductions = policy["reductions"]
        
        impact_matrix[policy_id] = {}
        for pollutant in pollutant_names:
            impact = reductions.get(pollutant, 0.0)
            impact_matrix[policy_id][pollutant] = impact
            all_pollutants[pollutant].append(impact)
        
        log.info(f"Policy '{policy_id}' ({policy['type']}): {reductions}")
    
    # Combined impact (max per pollutant across all policies)
    # This assumes multiple policies don't stack linearly; take the strongest
    combined = {}
    for pollutant, impacts in all_pollutants.items():
        combined[pollutant] = max(impacts) if impacts else 0.0
    
    impact_matrix["combined"] = combined
    
    log.info(f"Combined max reduction per pollutant: {combined}")
    return impact_matrix

def detect_trend(values: np.ndarray) -> str:
    """
    Detect AQI trend from forecast values.
    Returns: "Improving", "Worsening", "Stable"
    """
    if len(values) < 2:
        return "Stable"
    
    # Fit a line to the values
    coeffs = np.polyfit(range(len(values)), values, 1)
    slope = coeffs[0]
    
    if slope < -5:
        return "Improving"
    elif slope > 5:
        return "Worsening"
    else:
        return "Stable"

def estimate_aqi_change_per_policy(baseline_aqi: np.ndarray, 
                                    impact_matrix: Dict,
                                    policy_id: str) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Step 3: Detect Trends & Estimate AQI Change
    
    For a given policy, estimate how it shifts the baseline AQI forecast.
    Uses the impact matrix to compute policy-adjusted AQI.
    
    Returns:
        - Modified AQI array (what AQI would be with policy)
        - Trend analysis dict
    """
    log.info(f"\nStep 3: Computing AQI change for policy '{policy_id}'")
    
    # Rough approach: average the pollutant reductions to create overall AQI reduction
    if policy_id not in impact_matrix:
        log.warning(f"Policy '{policy_id}' not in impact matrix")
        return baseline_aqi.copy(), {"trend": "Unknown", "change": 0}
    
    pollutant_impacts = impact_matrix[policy_id]
    avg_reduction = np.mean(list(pollutant_impacts.values()))
    
    # Apply reduction to AQI (multiplicative)
    mitigation_factor = 1.0 - avg_reduction
    modified_aqi = baseline_aqi * mitigation_factor
    
    # Detect trends
    baseline_trend = detect_trend(baseline_aqi)
    policy_trend = detect_trend(modified_aqi)
    
    # Compute average change
    avg_change = np.mean(baseline_aqi - modified_aqi)
    pct_change = (avg_change / np.mean(baseline_aqi) * 100) if np.mean(baseline_aqi) > 0 else 0
    
    analysis = {
        "policy_id": policy_id,
        "baseline_trend": baseline_trend,
        "policy_trend": policy_trend,
        "avg_reduction_percent": avg_reduction * 100,
        "absolute_aqi_change": -avg_change,
        "percent_aqi_change": -pct_change,
        "final_aqi_mean": np.mean(modified_aqi),
        "baseline_aqi_mean": np.mean(baseline_aqi)
    }
    
    log.info(f"  Baseline: {baseline_trend} (mean: {analysis['baseline_aqi_mean']:.1f})")
    log.info(f"  Policy:   {policy_trend} (mean: {analysis['final_aqi_mean']:.1f})")
    log.info(f"  Change:   {-pct_change:.1f}% reduction ({-avg_change:.1f} AQI points)")
    
    return modified_aqi, analysis

def generate_modified_predictions(baseline_aqi: np.ndarray,
                                   policies: Dict[str, Any],
                                   forecast_dates: List,
                                   pollutant_predictions: np.ndarray) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Step 4 & 5: Modify AQI Presentation + Final Impact Summary
    """
    log.info("=" * 60)
    log.info("STEP 4: Modify AQI Presentation")
    log.info("STEP 5: Final Impact Summarization")
    log.info("=" * 60)
    
    # Compute impact matrix
    impact_matrix = compute_policy_impact_matrix(policies, ["pm25", "pm10", "o3", "no2", "so2"])
    
    results_df = pd.DataFrame({
        'Forecast_Time': forecast_dates,
        'Baseline_AQI': baseline_aqi.round(1)
    })
    
    trend_analyses = {}
    max_improvement = 0.0  # Ensure this is a float
    best_policy = None
    
    # Generate modified AQI for each policy
    for policy in policies.get("policies", []):
        policy_id = policy["id"]
        # modified_aqi is the NEW AQI forecast string
        # analysis contains the reduction stats
        modified_aqi, analysis = estimate_aqi_change_per_policy(baseline_aqi, impact_matrix, policy_id)
        
        results_df[f'Policy_{policy["type"].upper()}'] = modified_aqi.round(1)
        trend_analyses[policy_id] = analysis
        
        # FIX: Ensure we use the absolute change (points saved) to track 'best'
        # We use abs() because analysis['absolute_aqi_change'] might be stored as a negative
        current_improvement = abs(analysis["absolute_aqi_change"])
        if current_improvement > max_improvement:
            max_improvement = current_improvement
            best_policy = policy
    
    # Combined policy effect (The 'Vibe' of all policies working together)
    combined_reduction = max(impact_matrix.get("combined", {}).values()) if impact_matrix.get("combined") else 0
    combined_aqi = baseline_aqi * (1.0 - combined_reduction)
    results_df['Combined_Policy_AQI'] = combined_aqi.round(1)
    
    # Calculate Overall % Improvement based on the best policy or combined
    # Here we use the max_improvement points vs the baseline mean
    baseline_mean = np.mean(baseline_aqi)
    improvement_pct = (max_improvement / baseline_mean * 100) if baseline_mean > 0 else 0.0

    # Summary statistics
    summary = {
        "total_policies": len(policies.get("policies", [])),
        "baseline_mean_aqi": float(round(baseline_mean, 1)),
        "baseline_max_aqi": float(round(np.max(baseline_aqi), 1)),
        "combined_policy_mean_aqi": float(round(np.mean(combined_aqi), 1)),
        "combined_policy_max_aqi": float(round(np.max(combined_aqi), 1)),
        "overall_improvement_points": float(round(max_improvement, 1)),
        "overall_improvement_percent": float(round(improvement_pct, 1)),
        "best_policy": best_policy["type"].upper() if best_policy else "N/A",
        "baseline_trend": detect_trend(baseline_aqi),
        "combined_trend": detect_trend(combined_aqi),
        "policy_analyses": trend_analyses
    }
    
    log.info(f"\n{'='*60}")

    log.info("FINAL IMPACT SUMMARY")

    log.info(f"{'='*60}")

    log.info(f"Total Policies:              {summary['total_policies']}")

    log.info(f"Baseline Mean AQI:           {summary['baseline_mean_aqi']:.1f}")

    log.info(f"Combined Policy Mean AQI:    {summary['combined_policy_mean_aqi']:.1f}")

    log.info(f"Overall Improvement:         {summary['overall_improvement_percent']:.1f}% ({summary['overall_improvement_points']:.1f} points)")

    log.info(f"Best Single Policy:          {summary['best_policy']}")

    log.info(f"Baseline Trend:              {summary['baseline_trend']}")

    log.info(f"With Policies:               {summary['combined_trend']}")

    log.info(f"{'='*60}\n")

    
    # ... (Keep the logging code below)
    return results_df, summary

def print_impact_report(results_df: pd.DataFrame, summary: Dict[str, Any], location_name: str):
    """Pretty print the results"""
    print("\n" + "="*120)
    print(f"COMPREHENSIVE POLICY IMPACT REPORT: {location_name}")
    print("="*120)
    print(results_df.to_string(index=False))
    print("="*120)
    print(f"\nSUMMARY:")
    print(f"  Baseline Mean AQI:        {summary['baseline_mean_aqi']:.1f}")
    print(f"  Combined Policy AQI:      {summary['combined_policy_mean_aqi']:.1f}")
    print(f"  Overall Improvement:      {summary['overall_improvement_percent']:.1f}% ({summary['overall_improvement_points']:.1f} points)")
    print(f"  Best Policy:              {summary['best_policy']}")
    print(f"  Trend Change:             {summary['baseline_trend']} → {summary['combined_trend']}")
    print("="*120 + "\n")

if __name__ == "__main__":
    # Test
    baseline_aqi = np.array([250, 240, 230, 220, 210, 200, 190, 180])
    forecast_dates = [f"Hour {i*3}" for i in range(len(baseline_aqi))]
    
    test_policies = {
        "policies": [
            {
                "id": "transport_1",
                "type": "transport",
                "description": "Reduce vehicles",
                "intensity": 0.3,
                "reductions": {"pm25": 0.20, "pm10": 0.18, "no2": 0.35, "o3": 0.05, "so2": 0.10}
            }
        ]
    }
    
    results_df, summary = generate_modified_predictions(baseline_aqi, test_policies, forecast_dates, None)
    print_impact_report(results_df, summary, "Test Location")
