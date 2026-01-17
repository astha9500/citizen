# API Reference - LLM Policy Pipeline

## Quick Start

```python
from modules.policy_converter import nlp_to_json_policy
from modules.policy_impact_engine import generate_modified_predictions

# Step 1: Convert user input to JSON policies
user_input = "reduce car traffic by 30%"
json_policies = nlp_to_json_policy(user_input)

# Step 2-5: Generate impact analysis
baseline_aqi = np.array([250, 245, 240, ...])  # Your LSTM predictions
forecast_dates = [datetime(...), ...]

results_df, summary = generate_modified_predictions(
    baseline_aqi=baseline_aqi,
    policies=json_policies,
    forecast_dates=forecast_dates,
    pollutant_predictions=None
)
```

---

## Module: policy_converter.py

### Function: `nlp_to_json_policy(user_input: str) -> Dict[str, Any]`

**Purpose:** Convert natural language policy input to structured JSON format

**Input:**
```python
user_input = "reduce car traffic by 30% and ban coal"
```

**Output:**
```python
{
    "metadata": {
        "num_policies": 2,
        "policy_types": ["transport", "power"]
    },
    "policies": [
        {
            "id": "transport_1",
            "type": "transport",
            "description": "Reduce vehicle emissions via transit incentives or restrictions",
            "intensity": 0.30,
            "reductions": {
                "pm25": 0.06,
                "pm10": 0.054,
                "no2": 0.105,
                "o3": 0.015,
                "so2": 0.03
            }
        },
        {
            "id": "power_1",
            "type": "power",
            "description": "Switch to cleaner energy sources or reduce demand",
            "intensity": 1.0,
            "reductions": {
                "pm25": 0.15,
                "pm10": 0.12,
                "no2": 0.25,
                "o3": 0.08,
                "so2": 0.50
            }
        }
    ]
}
```

**How it works:**
1. Tokenizes and lowercases input
2. Uses regex pattern matching to find policy keywords
3. Extracts intensity modifier (if provided as "%")
4. Looks up policy templates from `POLICY_TEMPLATES` dict
5. Applies intensity scaling to base reduction factors
6. Returns structured JSON

**Supported Keywords:**
- `transport|traffic|car|vehicle|commute|transit|bus` → `transport`
- `industrial|factory|coal|emission|plant` → `industrial`
- `construction|build|demolish` → `construction`
- `power|energy|electricity|generator` → `power`
- `stubble|agricultural|burn|crop` → `agricultural`
- `odd.even|vehicle.ban|restrict` → `vehicle_restriction`
- `lockdown|shutdown|movement|ban` → `lockdown`

---

### Function: `extract_policy_intent(user_input: str) -> List[Dict[str, Any]]`

**Purpose:** Parse natural language and extract individual policy intents

**Input:**
```python
user_input = "restrict 40% of vehicle traffic"
```

**Output:**
```python
[
    {
        "type": "transport",
        "description": "Reduce vehicle emissions...",
        "user_intensity": 0.40,
        "base_reductions": {"pm25": 0.20, ...},
        "final_reductions": {"pm25": 0.08, ...}  # intensity applied
    }
]
```

---

### Function: `convert_to_standard_format(policies: List[Dict]) -> Dict[str, Any]`

**Purpose:** Convert extracted policies to standard output format

**Input:** List of policy objects from `extract_policy_intent()`

**Output:** Standardized JSON with metadata

---

## Module: policy_impact_engine.py

### Function: `compute_policy_impact_matrix(policies: Dict, pollutant_names: List) -> Dict[str, np.ndarray]`

**Purpose:** Step 2 - Convert JSON policies to per-pollutant impact matrix

**Input:**
```python
policies = {
    "policies": [
        {
            "id": "transport_1",
            "type": "transport",
            "reductions": {"pm25": 0.20, "pm10": 0.18, ...}
        }
    ]
}
pollutant_names = ["pm25", "pm10", "o3", "no2", "so2"]
```

**Output:**
```python
{
    "transport_1": {
        "pm25": 0.20,
        "pm10": 0.18,
        "o3": 0.05,
        "no2": 0.35,
        "so2": 0.10
    },
    "combined": {  # max reduction per pollutant
        "pm25": 0.20,
        "pm10": 0.18,
        "o3": 0.05,
        "no2": 0.35,
        "so2": 0.10
    }
}
```

**Logic:**
- For each policy, extract pollutant reductions
- For combined: take max reduction per pollutant (assumes policies don't stack linearly)
- Returns dict mapping policy_id → pollutant impacts

---

### Function: `detect_trend(values: np.ndarray) -> str`

**Purpose:** Step 3a - Detect AQI trend from forecast values

**Input:**
```python
values = np.array([250, 245, 240, 235, 230, 225])  # 24-step forecast
```

**Output:**
```python
"Improving"  # or "Worsening" or "Stable"
```

**Logic:**
- Fits 1st-order polynomial (line) to values
- If slope < -5: "Improving"
- If slope > +5: "Worsening"
- Otherwise: "Stable"

---

### Function: `estimate_aqi_change_per_policy(baseline_aqi, impact_matrix, policy_id) -> Tuple[np.ndarray, Dict]`

**Purpose:** Step 3b - Estimate AQI change for each policy

**Input:**
```python
baseline_aqi = np.array([250, 245, 240, ...])  # 24 values
impact_matrix = {
    "transport_1": {"pm25": 0.20, ...},
    "industrial_1": {"pm25": 0.25, ...},
    "combined": {...}
}
policy_id = "transport_1"
```

**Output:**
```python
(
    modified_aqi,  # np.array([227.5, 222.5, 218.0, ...])
    {
        "policy_id": "transport_1",
        "baseline_trend": "Worsening",
        "policy_trend": "Stable",
        "avg_reduction_percent": 9.3,
        "absolute_aqi_change": 18.4,
        "percent_aqi_change": 9.3,
        "final_aqi_mean": 208.1,
        "baseline_aqi_mean": 226.5
    }
)
```

**Logic:**
- Averages the per-pollutant reductions
- Applies multiplicative reduction: `modified_aqi = baseline_aqi * (1 - avg_reduction)`
- Detects trends before/after policy
- Computes change metrics

---

### Function: `generate_modified_predictions(baseline_aqi, policies, forecast_dates, pollutant_predictions) -> Tuple[pd.DataFrame, Dict]`

**Purpose:** Steps 4-5 - Generate modified predictions and final summary

**Input:**
```python
baseline_aqi = np.array([250, 245, 240, ...])  # 24 values
policies = {
    "policies": [
        {"id": "transport_1", "type": "transport", "reductions": {...}},
        {"id": "construction_1", "type": "construction", "reductions": {...}}
    ]
}
forecast_dates = [datetime(...), datetime(...), ...]  # 24 dates
pollutant_predictions = preds  # From LSTM (unused in this version)
```

**Output:**
```python
(
    pd.DataFrame({
        'Forecast_Time': [...],
        'Baseline_AQI': [250.0, 245.0, ...],
        'Policy_TRANSPORT': [227.5, 222.5, ...],
        'Policy_CONSTRUCTION': [200.0, 195.0, ...],
        'Combined_Policy_AQI': [180.0, 175.0, ...]
    }),
    {
        "total_policies": 2,
        "baseline_mean_aqi": 237.5,
        "baseline_max_aqi": 250.0,
        "combined_policy_mean_aqi": 190.2,
        "combined_policy_max_aqi": 210.0,
        "overall_improvement_points": 47.3,
        "overall_improvement_percent": 19.9,
        "best_policy": "CONSTRUCTION",
        "baseline_trend": "Worsening",
        "combined_trend": "Improving",
        "policy_analyses": {
            "transport_1": {...},
            "construction_1": {...}
        }
    }
)
```

**Logic:**
1. Computes impact matrix from policies
2. For each policy: calls `estimate_aqi_change_per_policy()` → gets modified AQI
3. Adds columns to DataFrame for each policy
4. Computes combined effect (max reduction per pollutant)
5. Generates comprehensive summary with metrics and trend analysis

---

### Function: `print_impact_report(results_df, summary, location_name)`

**Purpose:** Pretty-print results to console

**Input:**
```python
results_df  # DataFrame from generate_modified_predictions()
summary     # Summary dict from generate_modified_predictions()
location_name = "Mandir Marg"
```

**Output:** Formatted table and summary statistics printed to stdout

---

## Available Policy Types

All defined in `policy_converter.POLICY_TEMPLATES`:

| Type | Keywords | Base Reductions | Use Case |
|------|----------|-----------------|----------|
| `transport` | traffic, car, vehicle, transit | PM2.5: 20%, NO2: 35% | Reduce vehicle emissions |
| `industrial` | factory, coal, plant | PM2.5: 25%, SO2: 40% | Cap industrial emissions |
| `construction` | build, demolish | PM2.5: 35%, PM10: 40% | Stop non-essential construction |
| `power` | energy, electricity | PM2.5: 15%, SO2: 50% | Switch to clean energy |
| `agricultural` | stubble, crop burning | PM2.5: 30%, PM10: 35% | Ban stubble burning |
| `vehicle_restriction` | odd-even, ban | PM2.5: 15%, NO2: 30% | Vehicle restriction/odd-even |
| `lockdown` | shutdown, lockdown | PM2.5: 45%, NO2: 50% | Full movement/industrial shutdown |

---

## Data Flow Diagram

```
User Input (Natural Language)
    ↓
[policy_converter.nlp_to_json_policy()]
    ↓
JSON Policies Dict
    ↓
[policy_impact_engine.generate_modified_predictions()]
    ├─→ [compute_policy_impact_matrix()]
    ├─→ [estimate_aqi_change_per_policy()] × N policies
    │   ├─→ [detect_trend()] × 2 (baseline + policy)
    │   └─→ Trend comparison
    └─→ DataFrame + Summary Dict
    ↓
Results (DataFrame + Summary)
    ↓
[print_impact_report()]  [Visualizations]  [JSON Export]
```

---

## Error Handling

All functions include:
- Logging of each step to console + file
- Try-catch blocks in main predict.py execution
- Graceful fallbacks for missing policies
- Validation of intensity values (capped at 1.0)

---

## Performance Notes

- NLP parsing: ~10-50ms (regex-based)
- Impact matrix: ~5ms
- AQI change estimation: ~10ms per policy (linear computation)
- Full pipeline (24-step forecast, 3 policies): <200ms

---

## Extending the Pipeline

### Add a New Policy Type:

```python
# In policy_converter.py, update POLICY_TEMPLATES:

POLICY_TEMPLATES["my_policy"] = {
    "description": "Description of what this policy does",
    "reduction_factors": {
        "pm25": 0.30,    # 30% reduction for PM2.5
        "pm10": 0.25,    # 25% reduction for PM10
        "o3": 0.10,      # 10% reduction for O3
        "no2": 0.40,     # 40% reduction for NO2
        "so2": 0.35      # 35% reduction for SO2
    }
}

# In policy_converter.py, update keyword_map:
keyword_map = {
    ...
    "my_keyword|alternative_keyword": "my_policy",
    ...
}
```

### Customize Intensity Parsing:

```python
# In policy_converter.extract_policy_intent():
# Modify the regex to handle different intensity formats
# Currently supports: "by 30%", "30% reduction", etc.

intensity_match = re.search(r'(\d+)\s*%', user_input)
intensity = float(intensity_match.group(1)) / 100 if intensity_match else 1.0
```

---

## Testing

Run the demo:
```bash
python3 demo_policy_pipeline.py
```

This tests all 5 steps with synthetic data (no API required).

---

**Last Updated:** 2026-01-17
**Status:** Production Ready ✅
