#!/usr/bin/env python3
"""
QUICK START GUIDE - LLM Policy Impact Pipeline

This script demonstrates all 5 steps with minimal setup.
No external API calls required. Runs in <1 second.
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

# Example 1: Parse natural language into JSON policies
print("\n" + "="*80)
print("STEP 1: Natural Language → JSON Policy")
print("="*80)

from modules.policy_converter import nlp_to_json_policy

user_input = "reduce car traffic by 30%"
print(f"\n📝 User Input: '{user_input}'")

policies = nlp_to_json_policy(user_input)
print(f"\n✓ Policies Extracted: {len(policies['policies'])} policy types")
for p in policies['policies']:
    print(f"  • {p['type'].upper()} at {p['intensity']:.0%} intensity")
    print(f"    Reductions: PM2.5={p['reductions']['pm25']:.1%}, NO2={p['reductions']['no2']:.1%}")

# Example 2: Generate impact analysis
print("\n" + "="*80)
print("STEPS 2-5: Impact Analysis & Modified Predictions")
print("="*80)

import numpy as np
from datetime import datetime, timedelta
from modules.policy_impact_engine import generate_modified_predictions, print_impact_report

# Simulate baseline forecast
baseline_aqi = np.array([250, 245, 240, 235, 230, 225, 220, 215,
                         210, 205, 200, 195, 190, 185, 180, 175,
                         170, 165, 160, 155, 150, 145, 140, 135])

now = datetime.now()
forecast_dates = [now + timedelta(hours=(i+1)*3) for i in range(len(baseline_aqi))]

print(f"\n📊 Baseline AQI Forecast:")
print(f"   {len(baseline_aqi)} time steps (72 hours)")
print(f"   Mean: {np.mean(baseline_aqi):.1f} (Status: {'🔴 SEVERE' if np.mean(baseline_aqi) > 300 else '🟠 UNHEALTHY' if np.mean(baseline_aqi) > 200 else '🟡 MODERATE'})")

# Run impact analysis
results_df, summary = generate_modified_predictions(
    baseline_aqi=baseline_aqi,
    policies=policies,
    forecast_dates=forecast_dates,
    pollutant_predictions=None
)

# Display results
print_impact_report(results_df, summary, "Example Location")

# Example 3: Show modified predictions
print("\n" + "="*80)
print("📈 Sample: First 6 hours of modified predictions")
print("="*80)
print(results_df.head(6).to_string(index=False))

# Example 4: Try a more complex policy
print("\n\n" + "="*80)
print("BONUS: Complex Multi-Policy Input")
print("="*80)

complex_input = "ban construction, reduce coal power by 50%, and stop vehicle traffic"
print(f"\n📝 User Input: '{complex_input}'")

complex_policies = nlp_to_json_policy(complex_input)
print(f"\n✓ Policies Extracted: {len(complex_policies['policies'])} policy types")
for p in complex_policies['policies']:
    print(f"  • {p['type'].upper()} at {p['intensity']:.0%}")

complex_results, complex_summary = generate_modified_predictions(
    baseline_aqi=baseline_aqi,
    policies=complex_policies,
    forecast_dates=forecast_dates,
    pollutant_predictions=None
)

print(f"\n📊 Impact Summary:")
print(f"  Overall Improvement: {complex_summary['overall_improvement_percent']:.1f}% "
      f"({complex_summary['overall_improvement_points']:.1f} AQI points)")
print(f"  Baseline Mean AQI: {complex_summary['baseline_mean_aqi']:.1f}")
print(f"  With Policies: {complex_summary['combined_policy_mean_aqi']:.1f}")
print(f"  Best Single Policy: {complex_summary['best_policy']}")

print("\n" + "="*80)
print("✅ ALL 5 STEPS WORKING!")
print("="*80)
print("\nNext steps:")
print("  1. View detailed documentation:")
print("     - PIPELINE_IMPLEMENTATION.md (architecture)")
print("     - OUTPUT_EXAMPLES.md (4 full examples)")
print("     - API_REFERENCE.md (function reference)")
print("\n  2. Run with real data:")
print("     $ python3 predict.py")
print("\n  3. Test with your own policy inputs:")
print("     from modules.policy_converter import nlp_to_json_policy")
print("     from modules.policy_impact_engine import generate_modified_predictions")
print("\n" + "="*80 + "\n")
