import torch
import pandas as pd
import numpy as np
import joblib
from model.real_model import MultiStepLSTM, get_indian_aqi

# --- CONFIG ---
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
ALL_GASES = ['pm25', 'pm10', 'o3', 'no2', 'so2', 'aqi']
FEATURES = ALL_GASES + ['hour', 'day_of_week', 'location_encoded']
TARGETS = ["pm25", "pm10", "o3", "no2", "so2"] 

# Load model and scalers
model = MultiStepLSTM(len(FEATURES), 128, 24, len(TARGETS)).to(DEVICE)
model.load_state_dict(torch.load('aqi_3day_forecast.pth', map_location=DEVICE))
model.eval()

f_scaler = joblib.load('f_scaler.pkl')
t_scaler = joblib.load('t_scaler.pkl')

def run_prediction(df):
    scaled_input = f_scaler.transform(df[FEATURES])
    tensor = torch.tensor(scaled_input, dtype=torch.float32).unsqueeze(0).to(DEVICE)
    with torch.no_grad():
        output_scaled = model(tensor)
        preds = t_scaler.inverse_transform(output_scaled.cpu().numpy()[0])

    # Calculate AQI from index 0 (pm25) and index 1 (pm10)
    aqi_values = np.array([get_indian_aqi(p[0], p[1]) for p in preds])
    return aqi_values

def simulate_policy_aqi(input_df, policy):
    """Compares baseline vs policy predictions."""
    baseline_aqi = run_prediction(input_df)

    policy_df = input_df.copy()
    for pollutant, reduction in policy.items():
        if pollutant in policy_df.columns:
            policy_df[pollutant] = policy_df[pollutant] * (1 - reduction)

    policy_aqi = run_prediction(policy_df)
    return baseline_aqi, policy_aqi