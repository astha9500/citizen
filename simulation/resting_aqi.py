import numpy as np

def calculate_resting_aqi(policy_aqi):
    """
    Takes the average of the last 12 hours (4 steps) 
    to estimate the stabilized level.
    """
    # Averaging the final steps of the 72-hour forecast
    resting_val = np.mean(policy_aqi[-4:])
    return round(resting_val, 2)