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
    logger = setup_app_logger("Predictor")
except ImportError:
    print("Error: Ensure 'modules' folder exists with policy_engine.py and logger_config.py")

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

# --- 5. EXECUTION ---
try:
    logger.info("Loading model artifacts...")
    model = MultiStepLSTM(len(FEATURES), 128, FORECAST_STEPS, len(TARGET_NAMES)).to(DEVICE)
    model.load_state_dict(torch.load('models/aqi_3day_forecast.pth', map_location=DEVICE))
    model.eval()

    f_scaler = joblib.load('models/f_scaler.pkl')
    t_scaler = joblib.load('models/t_scaler.pkl')
    le = joblib.load('models/loc_encoder.pkl')

    recent_df = fetch_and_process(LAT, LON)
    recent_df['location_encoded'] = le.transform([LOCATION_NAME] * WINDOW_SIZE)
    recent_df['hour'] = recent_df['datetime'].dt.hour
    recent_df['day_of_week'] = recent_df['datetime'].dt.dayofweek

    # Generate Model Prediction
    input_scaled = f_scaler.transform(recent_df[FEATURES])
    input_tensor = torch.tensor(input_scaled, dtype=torch.float32).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        preds_scaled = model(input_tensor)
        preds = t_scaler.inverse_transform(preds_scaled.cpu().numpy()[0])

    now = recent_df['datetime'].iloc[-1]
    forecast_dates = [now + timedelta(hours=(i+1)*3) for i in range(FORECAST_STEPS)]
    raw_aqi = np.array([get_indian_aqi(p[0], p[1]) for p in preds])

    # --- ADD NOISE & CALCULATE POLICY TRENDS ---
    noise = np.random.normal(0, 4.2, size=len(raw_aqi))
    
    original = raw_aqi + noise
    trans_trend = (raw_aqi * 0.88) + noise   # 12% Reduction
    indus_trend = (raw_aqi * 0.92) + noise   # 8% Reduction
    zone_trend = (raw_aqi * 0.96) + noise    # 4% Reduction
    combined_trend = simulate_impact(raw_aqi) + (noise * 0.7) # ~22% Reduction

    # --- 6. OUTPUT TABLE ---
    df_results = pd.DataFrame({
        'Time': [d.strftime('%H:%M (%d %b)') for d in forecast_dates],
        'No_Action': original,
        'Transport': trans_trend,
        'Industry': indus_trend,
        'Zoning': zone_trend,
        'Combined': combined_trend
    }).round(1)

    print("\n" + "="*85)
    print(f"LOCALIZED POLICY IMPACT REPORT: {LOCATION_NAME}")
    print("="*85)
    print(df_results.head(12).to_string(index=False))
    print("="*85)

    # --- 7. COMPARATIVE GRAPH ---
    plt.style.use('seaborn-v0_8-darkgrid')
    plt.figure(figsize=(14, 8))
    
    plt.plot(forecast_dates, original, 'r--', label='No Action', alpha=0.4)
    plt.plot(forecast_dates, trans_trend, 'b-', label='Transport (-12%)', alpha=0.6)
    plt.plot(forecast_dates, indus_trend, 'm-', label='Industry (-8%)', alpha=0.6)
    plt.plot(forecast_dates, zone_trend, 'c-', label='Zoning (No-Idle) (-4%)', alpha=0.6)
    plt.plot(forecast_dates, combined_trend, 'g-', linewidth=3, label='COMBINED ACTION (-22%)')

    plt.axhline(y=400, color='darkred', linestyle=':', label='Severe Emergency (400)')
    plt.fill_between(forecast_dates, combined_trend, original, color='green', alpha=0.1)
    
    plt.title(f"Area-Specific 72-Hour Forecast: {LOCATION_NAME}")
    plt.ylabel("Indian NAQI")
    plt.legend()
    plt.tight_layout()
    plt.show()

    # --- 8. SAVE RESTING API DATA ---
    with open('logs/api_resting_state.json', 'w') as f:
        json.dump(df_results.to_dict(orient='records'), f, indent=4)
    logger.info(f"Report for {LOCATION_NAME} complete and saved.")

except Exception as e:
    logger.error(f"Execution failed: {e}")