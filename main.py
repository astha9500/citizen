import pandas as pd
import joblib
from policy.policy_rules import POLICIES
from simulation.simulate_aqi import simulate_policy_aqi
from simulation.aqi_trend import get_aqi_trend
from simulation.resting_aqi import calculate_resting_aqi

def main():
    # 1. Load Data
    try:
        df = pd.read_csv('data/final.csv')
    except FileNotFoundError:
        print("Error: 'data/final.csv' not found. Please check your folder structure.")
        return

    # 2. Feature Engineering
    df['datetime'] = pd.to_datetime(df['datetime'])
    df['hour'] = df['datetime'].dt.hour
    df['day_of_week'] = df['datetime'].dt.dayofweek
    
    try:
        le = joblib.load('loc_encoder.pkl')
        df['location_encoded'] = le.transform(df['location'])
    except Exception as e:
        print(f"Error loading or transforming location: {e}")
        return

    # 3. Prepare the Input Window (MUST MATCH TRAINING WINDOW_SIZE = 40)
    # Using 40 rows instead of 120 ensures the LSTM receives the correct input shape
    input_window = df.tail(40).copy() 

    # 4. Select Policy
    policy_key = "public_transport_30"
    policy_reductions = POLICIES[policy_key]["reductions"]
    policy_desc = POLICIES[policy_key]["description"]

    # 5. Run Double-Inference Simulation
    print(f"\n[SYSTEM] Simulating Impact for: {policy_desc}...")
    
    # baseline_aqi and policy_aqi will now be calculated using get_indian_aqi internally
    baseline_aqi, policy_aqi = simulate_policy_aqi(input_window, policy_reductions)

    # 6. Calculate Trends and Resting Value
    trend = get_aqi_trend(policy_aqi)
    resting_val = calculate_resting_aqi(policy_aqi)

    # 7. Final Dashboard Output
    print("\n" + "="*50)
    print("           CITIZEN IMPACT DASHBOARD           ")
    print("="*50)
    print(f"Forecast Direction:    {trend}")
    print(f"Predicted Resting AQI: {resting_val} (New Normal)")
    
    impact = round(baseline_aqi[0] - policy_aqi[0], 2)
    print(f"Immediate Benefit:     {impact} AQI Units Reduction")
    print("="*50 + "\n")

if __name__ == "__main__":
    main()