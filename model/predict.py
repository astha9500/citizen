import torch
import pandas as pd
import numpy as np
import joblib
import requests
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
load_dotenv()
API_KEY = os.getenv('OPENWEATHER_API_KEY')
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

WINDOW_SIZE = 40      # Match your training
FORECAST_STEPS = 24   # 72 hours
# FEATURES: Exactly 9 to match your saved model weights
ALL_GASES = ['pm25', 'pm10', 'o3', 'no2', 'so2', 'aqi']
FEATURES = ALL_GASES + ['hour', 'day_of_week', 'location_encoded']
# TARGETS: The 5 pollutants your model outputs
TARGET_NAMES = ["pm25", "pm10", "o3", "no2", "so2"]

# --- 2. INDIAN NAQI CALCULATOR ---
def get_indian_aqi(pm25, pm10):
    """Calculates Indian NAQI based on CPCB breakpoints."""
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

# Load Artifacts
model = MultiStepLSTM(len(FEATURES), 128, FORECAST_STEPS, len(TARGET_NAMES)).to(DEVICE)
model.load_state_dict(torch.load('aqi_3day_forecast.pth', map_location=DEVICE))
model.eval()

f_scaler = joblib.load('f_scaler.pkl')
t_scaler = joblib.load('t_scaler.pkl')
le = joblib.load('loc_encoder.pkl')

# --- 4. DATA PROCESSING ---
def fetch_and_process(lat, lon):
    end_ts = int(datetime.now().timestamp())
    start_ts = int((datetime.now() - timedelta(days=7)).timestamp())
    url = f"http://api.openweathermap.org/data/2.5/air_pollution/history?lat={lat}&lon={lon}&start={start_ts}&end={end_ts}&appid={API_KEY}"
    
    res = requests.get(url).json()
    if 'list' not in res: raise Exception(f"API Error: {res}")
    
    rows = []
    for e in res['list']:
        rows.append({
            'datetime': datetime.fromtimestamp(e['dt']),
            'aqi': e['main']['aqi'], 
            'no2': e['components']['no2'],
            'o3': e['components']['o3'],
            'so2': e['components']['so2'],
            'pm25': e['components']['pm2_5'],
            'pm10': e['components']['pm10']
        })
    
    df = pd.DataFrame(rows).set_index('datetime').resample('3H').mean()
    df = df.interpolate(method='time').ffill().bfill()
    return df.tail(WINDOW_SIZE).reset_index()

# --- 5. PREDICT AND PLOT ---
LAT, LON = 28.6328, 77.2011 
LOCATION_NAME = "Mandir Marg"

try:
    recent_df = fetch_and_process(LAT, LON)
    recent_df['location_encoded'] = le.transform([LOCATION_NAME] * WINDOW_SIZE)
    recent_df['hour'] = recent_df['datetime'].dt.hour
    recent_df['day_of_week'] = recent_df['datetime'].dt.dayofweek
    
    # Scale & Predict
    input_scaled = f_scaler.transform(recent_df[FEATURES])
    input_tensor = torch.tensor(input_scaled, dtype=torch.float32).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        preds_scaled = model(input_tensor)
        preds = t_scaler.inverse_transform(preds_scaled.cpu().numpy()[0])

    # Plotting
    now = recent_df['datetime'].iloc[-1]
    forecast_dates = [now + timedelta(hours=(i+1)*3) for i in range(FORECAST_STEPS)]
    aqi_forecast = [get_indian_aqi(p[0], p[1]) for p in preds]

    plt.style.use('seaborn-v0_8-darkgrid')
    fig, axes = plt.subplots(2, 1, figsize=(12, 10))

    # Plot individual pollutants (PM2.5 and PM10)
    axes[0].plot(forecast_dates, preds[:, 0], 'r-o', label='Predicted PM2.5')
    axes[0].plot(forecast_dates, preds[:, 1], 'b-s', label='Predicted PM10')
    axes[0].set_title(f"Pollutant Concentration Forecast: {LOCATION_NAME}")
    axes[0].legend()

    # Plot aggregate Indian AQI
    axes[1].plot(forecast_dates, aqi_forecast, 'g-D', linewidth=2, label='Predicted Indian NAQI')
    axes[1].axhline(y=400, color='darkred', linestyle='--', label='Severe (>400)')
    axes[1].fill_between(forecast_dates, 300, 400, color='orange', alpha=0.1, label='Very Poor Zone')
    axes[1].set_title("Overall Predicted Indian AQI Trend")
    axes[1].set_ylim(0, 500)
    axes[1].legend()

    plt.tight_layout()
    plt.show()

except Exception as e:
    print(f"Error: {e}")