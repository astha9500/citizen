import numpy as np

def get_aqi_trend(aqi_values):
    # Calculate the slope of the AQI over the 72 hours
    # range(len(aqi_values)) acts as the time (x-axis)
    slope = np.polyfit(range(len(aqi_values)), aqi_values, 1)[0]

    # Thresholds for sensitivity
    if slope < -0.1:
        return "Improving"
    elif slope > 0.1:
        return "Worsening"
    else:
        return "Stable"