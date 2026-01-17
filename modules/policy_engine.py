import numpy as np
from modules.logger_config import setup_app_logger

# Initialize Debugger
log = setup_app_logger("PolicyEngine")

def generate_policy_directives(predicted_aqi):
    """
    NLP Logic: Converts AQI numbers into policy strings.
    """
    avg_aqi = np.mean(predicted_aqi)
    directives = []

    # Policy 1: Transport (User Requested)
    if avg_aqi > 100:
        directives.append(f"MANDATE [TRANSPORT]: Divert 30% of commuters to public transit via fee hikes.")
    
    # Policy 2: Industrial (System Suggested)
    if np.max(predicted_aqi) > 200:
        directives.append(f"MANDATE [INDUSTRY]: 40% emission cap on coal-based plants in 50km radius.")
        
    # Policy 3: New Policy - Smart Zoning
    if avg_aqi > 150:
        directives.append(f"MANDATE [ZONING]: Automated 'No-Idle' zones active near hospitals/schools.")

    log.info(f"Generated {len(directives)} policy mandates for current forecast.")
    return directives

def simulate_impact(original_forecast):
    """
    Mathematical simulation of the policy effectiveness.
    Assumption: 30% transport shift + Industrial caps reduce AQI by ~22%.
    """
    log.debug("Simulating multi-step policy impact on forecast...")
    
    # Mitigation coefficient (0.78 = 22% reduction)
    mitigation_factor = 0.78
    
    # Apply reduction to show the improved trend
    policy_adjusted_trend = original_forecast * mitigation_factor
    
    log.info(f"Simulation: Original Mean {np.mean(original_forecast):.1f} -> Adjusted Mean {np.mean(policy_adjusted_trend):.1f}")
    return policy_adjusted_trend