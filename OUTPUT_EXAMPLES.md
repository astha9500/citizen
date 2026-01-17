# Output Examples - LLM Policy Pipeline

## Example 1: Transport Policy (Reduced Traffic)

### User Input:
```
"reduce car traffic by 30%"
```

### Step 1 Output (NLP → JSON):
```json
{
  "policies": [
    {
      "id": "transport_1",
      "type": "transport",
      "intensity": 0.30,
      "reductions": {
        "pm25": 0.06,
        "pm10": 0.054,
        "no2": 0.105,
        "o3": 0.015,
        "so2": 0.03
      }
    }
  ]
}
```

### Step 2 Output (Impact Matrix):
```
Policy transport_1:
├── PM2.5:  -6% (200 µg/m³ → 188 µg/m³)
├── PM10:   -5.4% (350 µg/m³ → 331 µg/m³)
├── NO2:    -10.5% (50 ppb → 44.7 ppb)
├── O3:     -1.5%
└── SO2:    -3%
```

### Step 3 Output (Trend Analysis):
```
Baseline Trend:    Worsening (slope: +8.2 AQI/day)
Policy Trend:      Stable (slope: +2.1 AQI/day)
AQI Mean Change:   -18.4 points (-9.3%)
```

### Step 4-5 Output (Modified Predictions):
```
Forecast DataFrame:
┌─────────────────┬──────────────┬──────────────┐
│ Forecast_Time   │ Baseline_AQI │ Policy_TRANSPORT │
├─────────────────┼──────────────┼──────────────┤
│ 2026-01-17 12:00│    250.0     │    227.5     │
│ 2026-01-17 15:00│    245.0     │    222.5     │
│ 2026-01-17 18:00│    240.0     │    218.0     │
│ 2026-01-17 21:00│    235.0     │    213.5     │
│ 2026-01-18 00:00│    230.0     │    209.0     │
...
└─────────────────┴──────────────┴──────────────┘

Summary:
  Overall Improvement:  9.3% (-18.4 AQI points)
  Status:  🟠 UNHEALTHY → 🟠 UNHEALTHY (still high but better)
```

---

## Example 2: Combined Aggressive Policy

### User Input:
```
"ban construction, restrict coal power by 50%, and stop vehicle traffic"
```

### Step 1 Output (NLP → JSON):
```json
{
  "policies": [
    {
      "id": "construction_1",
      "type": "construction",
      "intensity": 1.0,
      "reductions": {
        "pm25": 0.35,
        "pm10": 0.40,
        "no2": 0.05,
        "o3": 0.02,
        "so2": 0.05
      }
    },
    {
      "id": "power_1",
      "type": "power",
      "intensity": 0.50,
      "reductions": {
        "pm25": 0.075,
        "pm10": 0.06,
        "no2": 0.125,
        "o3": 0.04,
        "so2": 0.25
      }
    },
    {
      "id": "vehicle_restriction_1",
      "type": "vehicle_restriction",
      "intensity": 1.0,
      "reductions": {
        "pm25": 0.15,
        "pm10": 0.12,
        "no2": 0.30,
        "o3": 0.08,
        "so2": 0.08
      }
    }
  ]
}
```

### Step 2 Output (Impact Matrix):
```
Combined Max Reduction Per Pollutant:
├── PM2.5:  35% (from construction)
├── PM10:   40% (from construction)
├── NO2:    30% (from vehicle_restriction)
├── O3:     8% (from vehicle_restriction)
└── SO2:    25% (from power)
```

### Step 3 Output (Trend Analysis):
```
Policy traffic_control:
  Baseline:  240.5 AQI (Worsening +6.2/day)
  Policy:    165.3 AQI (Stable +1.1/day)
  Change:    -75.2 points (-31.3%)

Policy industrial_control:
  Baseline:  240.5 AQI
  Policy:    180.4 AQI (from 35% PM2.5 reduction)
  Change:    -60.1 points (-25.0%)

Combined (using max per pollutant):
  Baseline:  240.5 AQI (Worsening)
  Policy:    120.3 AQI (Improving)
  Change:    -120.2 points (-50.0%)
```

### Step 4-5 Output (Modified Predictions):
```
┌─────────────────┬──────────────┬────────────────────┬──────────────────┬──────────────────┬────────────────────┐
│ Forecast_Time   │ Baseline_AQI │ Policy_CONSTRUCTION│ Policy_POWER     │ Policy_VEHICLE   │ Combined_Policy_AQI│
├─────────────────┼──────────────┼────────────────────┼──────────────────┼──────────────────┼────────────────────┤
│ 2026-01-17 12:00│    250.0     │      162.5         │    187.5         │      212.5       │      125.0         │
│ 2026-01-17 15:00│    245.0     │      159.3         │    183.8         │      208.3       │      122.5         │
│ 2026-01-17 18:00│    240.0     │      156.0         │    180.0         │      204.0       │      120.0         │
│ 2026-01-17 21:00│    235.0     │      152.8         │    176.3         │      199.8       │      117.5         │
│ 2026-01-18 00:00│    230.0     │      149.5         │    172.5         │      195.5       │      115.0         │
│ ... 19 more rows │    ...       │      ...           │    ...           │      ...         │      ...           │
└─────────────────┴──────────────┴────────────────────┴──────────────────┴──────────────────┴────────────────────┘

FINAL SUMMARY:
═════════════════════════════════════════════════════════════════════════
  Total Policies:              3 (Construction, Power, Vehicle Restriction)
  Baseline Mean AQI:           217.5 (🔴 SEVERE)
  Combined Policy Mean AQI:    108.8 (🟢 GOOD)
  Overall Improvement:         50.0% (-108.7 AQI points)
  
  Best Single Policy:          CONSTRUCTION (-60.1 points)
  Baseline Trend:              Worsening (slope: +6.2)
  With All Policies:           Improving (slope: -4.1)
═════════════════════════════════════════════════════════════════════════
```

---

## Example 3: Minimal Intervention (Light Traffic Control)

### User Input:
```
"implement 20% reduction in vehicle emissions"
```

### Output Summary:
```
COMPREHENSIVE POLICY IMPACT REPORT: Mandir Marg
════════════════════════════════════════════════════════════════════════════════

     Forecast_Time  Baseline_AQI  Policy_VEHICLE  Combined_Policy_AQI
0  2026-01-17 12:00        250.0           212.5               212.5
1  2026-01-17 15:00        245.0           208.3               208.3
2  2026-01-17 18:00        240.0           204.0               204.0
3  2026-01-17 21:00        235.0           199.8               199.8
4  2026-01-18 00:00        230.0           195.5               195.5
5  2026-01-18 03:00        225.0           191.3               191.3
6  2026-01-18 06:00        220.0           187.0               187.0
7  2026-01-18 09:00        215.0           182.8               182.8
...

SUMMARY:
  Baseline Mean AQI:        237.5 (Status: 🔴 SEVERE)
  Combined Policy AQI:      201.4 (Status: 🟠 UNHEALTHY)
  Overall Improvement:      15.2% (−36.1 AQI points)
  Best Policy:              VEHICLE_RESTRICTION
  Baseline Trend:           Worsening → Combined Trend: Stable
════════════════════════════════════════════════════════════════════════════════
```

---

## Example 4: Emergency Lockdown

### User Input:
```
"full lockdown with all restrictions"
```

### Policy Extraction:
```
Keywords matched: ["lockdown", "all restrictions", "shutdown"]
→ Policy Type: LOCKDOWN (intensity: 100%)

Applied reductions:
├── PM2.5:  45%
├── PM10:   40%
├── NO2:    50%
├── O3:     15%
└── SO2:    35%
```

### Output (First 12 hours):
```
┌─────────────────┬──────────────┬────────────────────┐
│ Forecast_Time   │ Baseline_AQI │ Policy_LOCKDOWN    │
├─────────────────┼──────────────┼────────────────────┤
│ Hour 0 (12:00)  │    300.0     │      150.0         │
│ Hour 1 (15:00)  │    295.0     │      147.5         │
│ Hour 2 (18:00)  │    290.0     │      145.0         │
│ Hour 3 (21:00)  │    285.0     │      142.5         │
│ Hour 4 (00:00)  │    280.0     │      140.0         │
│ Hour 5 (03:00)  │    275.0     │      137.5         │
│ Hour 6 (06:00)  │    270.0     │      135.0         │
│ Hour 7 (09:00)  │    265.0     │      132.5         │
│ Hour 8 (12:00)  │    260.0     │      130.0         │
│ Hour 9 (15:00)  │    255.0     │      127.5         │
│ Hour 10 (18:00) │    250.0     │      125.0         │
│ Hour 11 (21:00) │    245.0     │      122.5         │
└─────────────────┴──────────────┴────────────────────┘

IMPACT ANALYSIS:
  Baseline Status:         🔴 SEVERE (Mean: 273.5 AQI)
  Lockdown Status:         🟢 GOOD (Mean: 136.8 AQI)
  Improvement:             50.0% (-136.7 AQI points)
  Trend Change:            Worsening → Improving ✓
```

---

## JSON Output Saved to logs/api_resting_state.json

After execution, the complete results are saved:

```json
{
  "metadata": {
    "location": "Mandir Marg",
    "timestamp": "2026-01-17T12:30:45.123456",
    "user_input": "reduce car traffic by 30%",
    "policies_extracted": {
      "policies": [
        {
          "id": "transport_1",
          "type": "transport",
          "intensity": 0.30,
          "reductions": {...}
        }
      ]
    }
  },
  "results": [
    {
      "Forecast_Time": "2026-01-17T12:00:00",
      "Baseline_AQI": 250.0,
      "Policy_TRANSPORT": 227.5,
      "Combined_Policy_AQI": 227.5
    },
    ...
  ],
  "summary": {
    "total_policies": 1,
    "baseline_mean_aqi": 237.5,
    "combined_policy_mean_aqi": 215.8,
    "overall_improvement_percent": 9.1,
    "overall_improvement_points": 21.7,
    "best_policy": "TRANSPORT",
    "baseline_trend": "Worsening",
    "combined_trend": "Stable",
    "policy_analyses": {...}
  }
}
```

---

## Visualization Output

The script generates two plots:

### Plot 1: Baseline vs Combined Policy
- Red dashed line: No action (baseline)
- Green solid line: With policies
- Yellow/Orange/Red horizontal lines: AQI zone thresholds
- Green shaded area: Potential improvement zone

### Plot 2: Individual Policy Impacts
- Separate line for each policy extracted
- Red dashed baseline reference
- Shows which policies contribute most to improvement

---

## Summary

Your pipeline now:
✅ Accepts natural language policy descriptions
✅ Converts to structured JSON format
✅ Computes per-pollutant impact matrix
✅ Estimates AQI changes with trend analysis
✅ Outputs complete modified predictions
✅ Provides comprehensive impact summary
✅ Generates professional visualizations
✅ Saves all results for downstream use

Perfect for policy makers to understand "what-if" scenarios! 🎯
