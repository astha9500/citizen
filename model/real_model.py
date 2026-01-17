import torch

class MultiStepLSTM(torch.nn.Module):
    def __init__(self, input_dim, hidden_dim, forecast_steps, target_dim):
        super().__init__()
        # Your model uses 2 LSTM layers with a dropout of 0.2
        self.lstm = torch.nn.LSTM(input_dim, hidden_dim, num_layers=2, batch_first=True, dropout=0.2)
        # The output layer maps to (forecast steps * target gases)
        self.fc = torch.nn.Linear(hidden_dim, forecast_steps * target_dim)
        self.forecast_steps = forecast_steps
        self.target_dim = target_dim
        
    def forward(self, x):
        # We take the hidden state (hn) of the last LSTM layer
        _, (hn, _) = self.lstm(x)
        out = self.fc(hn[-1])
        # Reshape the flat output back into a (Steps, Gases) sequence
        return out.view(-1, self.forecast_steps, self.target_dim)

def get_indian_aqi(pm25, pm10):
    """
    Calculates Indian National Air Quality Index (NAQI) based on CPCB 
    breakpoints for PM2.5 and PM10.
    """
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

    # Indian AQI is the maximum of the individual sub-indices
    return max(calc_pm25(pm25), calc_pm10(pm10))