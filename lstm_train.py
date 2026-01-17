import pandas as pd
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import joblib
from sklearn.preprocessing import MinMaxScaler, LabelEncoder
from tqdm import tqdm

# --- 1. CONFIGURATION ---
FILE_PATH = 'final.csv'
WINDOW_SIZE = 40    # Look back further (e.g., 5 days of history)
FORECAST_STEPS = 24    # 24 steps * 3 hours = 72 hours (3 days) prediction
BATCH_SIZE = 64
EPOCHS = 5        # Multi-step is harder, might need 20 epochs
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

ALL_GASES = ['pm25', 'pm10', 'o3', 'no2', 'so2', 'aqi']
FEATURES = ALL_GASES + ['hour', 'day_of_week', 'location_encoded']
TARGETS = ["pm25", "pm10", "o3", "no2", "so2"]

# --- 2. DATA PREPPING ---
df = pd.read_csv(FILE_PATH)
df['datetime'] = pd.to_datetime(df['datetime'])
df = df.sort_values(['location', 'datetime'])

le = LabelEncoder()
df['location_encoded'] = le.fit_transform(df['location'])
df['hour'] = df['datetime'].dt.hour
df['day_of_week'] = df['datetime'].dt.dayofweek
df[ALL_GASES] = df[ALL_GASES].interpolate(method='linear').bfill().ffill()

f_scaler, t_scaler = MinMaxScaler(), MinMaxScaler()
scaled_f = f_scaler.fit_transform(df[FEATURES])
scaled_t = t_scaler.fit_transform(df[TARGETS])

# --- 3. MULTI-STEP DATASET ---
class MultiStepAQIDataset(Dataset):
    def __init__(self, features, targets, window, forecast):
        self.X, self.y = [], []
        # Ensure we have enough data for both window and the forecast horizon
        for i in range(len(features) - window - forecast + 1):
            self.X.append(features[i : i + window])
            # y is now a block of future values
            self.y.append(targets[i + window : i + window + forecast])
            
        self.X = torch.tensor(np.array(self.X), dtype=torch.float32)
        self.y = torch.tensor(np.array(self.y), dtype=torch.float32)

    def __len__(self): return len(self.X)
    def __getitem__(self, i): return self.X[i], self.y[i]

split = int(0.8 * len(scaled_f))
train_loader = DataLoader(MultiStepAQIDataset(scaled_f[:split], scaled_t[:split], WINDOW_SIZE, FORECAST_STEPS), batch_size=BATCH_SIZE, shuffle=True)
val_loader = DataLoader(MultiStepAQIDataset(scaled_f[split:], scaled_t[split:], WINDOW_SIZE, FORECAST_STEPS), batch_size=BATCH_SIZE, shuffle=False)

# --- 4. MODEL (Flattened Output) ---
class MultiStepLSTM(nn.Module):
    def __init__(self, input_dim, hidden_dim, forecast_steps, target_dim):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers=2, batch_first=True, dropout=0.2)
        # Output layer size = (forecast steps) * (number of gases)
        self.fc = nn.Linear(hidden_dim, forecast_steps * target_dim)
        self.forecast_steps = forecast_steps
        self.target_dim = target_dim
        
    def forward(self, x):
        _, (hn, _) = self.lstm(x)
        out = self.fc(hn[-1])
        # Reshape to (Batch, Steps, Gases)
        return out.view(-1, self.forecast_steps, self.target_dim)

model = MultiStepLSTM(len(FEATURES), 128, FORECAST_STEPS, len(TARGETS)).to(DEVICE)
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
criterion = nn.MSELoss()

# --- 5. TRAINING ---
for epoch in range(EPOCHS):
    model.train()
    t_loss = 0
    for bx, by in tqdm(train_loader, desc=f"Epoch {epoch+1}"):
        bx, by = bx.to(DEVICE), by.to(DEVICE)
        optimizer.zero_grad()
        out = model(bx)
        loss = criterion(out, by)
        loss.backward()
        optimizer.step()
        t_loss += loss.item()

    # Validation
    model.eval()
    v_loss = 0
    with torch.no_grad():
        for vx, vy in val_loader:
            vx, vy = vx.to(DEVICE), vy.to(DEVICE)
            v_loss += criterion(model(vx), vy).item()
    
    print(f"Loss: {t_loss/len(train_loader):.6f} | Val Loss: {v_loss/len(val_loader):.6f}")

# Save
torch.save(model.state_dict(), 'aqi_3day_forecast.pth')
print("Multi-step model saved!")


# Add this to the end of your training script
joblib.dump(f_scaler, 'f_scaler.pkl')
joblib.dump(t_scaler, 't_scaler.pkl')
joblib.dump(le, 'loc_encoder.pkl')
print("All artifacts (pth, scalers, encoder) saved successfully!")