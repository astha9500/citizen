import torch
import matplotlib.pyplot as plt
from modules.policy_engine import generate_policy_directives, simulate_impact
from modules.logger_config import setup_app_logger

# Initialize main debugger
logger = setup_app_logger("MainPipeline")

def run_pipeline(forecast_dates, aqi_forecast):
    logger.info("Pipeline started: Integrating Model with Policy Engine.")

    # 1. Generate NLP Directives
    policies = generate_policy_directives(aqi_forecast)
    print("\n--- ACTIVE POLICY MANDATES ---")
    for p in policies:
        print(f"-> {p}")

    # 2. Simulate the 'Trend with Policies'
    policy_trend = simulate_impact(aqi_forecast)

    # 3. Final Output: Comparison Plot
    plt.figure(figsize=(12, 6))
    plt.plot(forecast_dates, aqi_forecast, color='red', linestyle='--', label='Original Trend (No Policy)')
    plt.plot(forecast_dates, policy_trend, color='green', linewidth=2, label='Forecast with Active Policies')
    
    plt.fill_between(forecast_dates, policy_trend, aqi_forecast, color='green', alpha=0.15, label='AQI Improvement Area')
    
    plt.title("Expected AQI Trend: Policy Impact Analysis", fontsize=14)
    plt.ylabel("AQI Value")
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    logger.info("Visualization generated. Displaying output...")
    plt.show()

# To use this: 
# At the bottom of your predict.py, simply call:
# run_pipeline(forecast_dates, aqi_forecast)