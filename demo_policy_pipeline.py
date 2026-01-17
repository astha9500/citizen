#!/usr/bin/env python3
"""
Quick demo of the LLM Policy Pipeline without needing OpenWeather API
Tests all 5 steps end-to-end
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

import numpy as np
from datetime import datetime, timedelta
from modules.policy_converter import nlp_to_json_policy
from modules.policy_impact_engine import generate_modified_predictions, print_impact_report

def demo_pipeline():
    """Demonstrate the complete 5-step pipeline"""
    
    print("\n" + "="*80)
    print("LLM-BASED POLICY IMPACT PIPELINE DEMO")
    print("="*80)
    
    # Simulate baseline AQI forecast (24 steps)
    baseline_aqi = np.array([
        250, 245, 240, 235, 230, 225, 220, 215,  # Hours 0-7
        210, 205, 200, 195, 190, 185, 180, 175,  # Hours 8-15
        170, 165, 160, 155, 150, 145, 140, 135   # Hours 16-23
    ])
    
    # Generate forecast dates
    now = datetime.now()
    forecast_dates = [now + timedelta(hours=(i+1)*3) for i in range(len(baseline_aqi))]
    
    print(f"\n📊 Baseline AQI Forecast:")
    print(f"   Mean: {np.mean(baseline_aqi):.1f}")
    print(f"   Range: {np.min(baseline_aqi):.1f} - {np.max(baseline_aqi):.1f}")
    print(f"   Status: {'🔴 SEVERE' if np.mean(baseline_aqi) > 300 else '🟠 UNHEALTHY' if np.mean(baseline_aqi) > 200 else '🟡 MODERATE'}")
    
    # Test multiple policy inputs
    test_policies = [
        "reduce car traffic by 30%",
        "stop construction and ban coal power",
        "reduce transportation 40% and control industry 50%"
    ]
    
    for policy_input in test_policies:
        print(f"\n{'='*80}")
        print(f"TEST CASE: '{policy_input}'")
        print(f"{'='*80}")
        
        # STEP 1: NLP → JSON
        json_policies = nlp_to_json_policy(policy_input)
        print(f"\n✓ Step 1 Complete: Extracted {len(json_policies['policies'])} policy types")
        for p in json_policies['policies']:
            print(f"  - {p['type'].upper()} (intensity: {p['intensity']:.0%})")
        
        # STEP 2-5: Impact analysis
        results_df, summary = generate_modified_predictions(
            baseline_aqi=baseline_aqi,
            policies=json_policies,
            forecast_dates=forecast_dates,
            pollutant_predictions=None
        )
        
        # Display results
        print_impact_report(results_df, summary, "Demo Location")
        
        # Show modified predictions
        print("\n📈 Modified Prediction Sample (First 8 hours):")
        print(results_df.head(8).to_string(index=False))
    
    print("\n" + "="*80)
    print("DEMO COMPLETE - All 5 Steps Working Successfully!")
    print("="*80)
    print("\nNOTE: To use with real OpenWeather data, run:")
    print("  python3 predict.py")
    print("\nThe pipeline will:")
    print("  1️⃣ Fetch current AQI from OpenWeather API")
    print("  2️⃣ Generate 24-step LSTM forecast")
    print("  3️⃣ Accept your natural language policy input")
    print("  4️⃣ Convert to JSON policy format")
    print("  5️⃣ Compute impact matrix per pollutant")
    print("  6️⃣ Estimate AQI changes and trends")
    print("  7️⃣ Display modified predictions")
    print("  8️⃣ Generate comparison visualizations\n")

if __name__ == "__main__":
    demo_pipeline()
