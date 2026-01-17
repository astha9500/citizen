# Groq-Integrated Real-Time Policy Impact Pipeline - READY TO USE

## ✅ What You Have

**Everything is now integrated into main.py with Groq LLama 3.8B Instant**

### How It Works:

```
User enters policy (natural language)
    ↓
Groq LLM converts to JSON in REAL-TIME
    ↓
Load LSTM baseline AQI forecast
    ↓
Apply impact analysis (5 steps)
    ↓
Return modified predictions with all policy variants
```

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

Create `.env` file with:
```
GROQ_API_KEY=your_groq_api_key_here
OPENWEATHER_API_KEY=your_openweather_key_here
```

Get free API keys:
- **Groq**: https://console.groq.com
- **OpenWeather**: https://openweathermap.org/api

### 3. Run Interactive Mode

```bash
python3 main.py
```

Then:
1. Select location (1-3)
2. Enter policy in natural language
3. Watch Groq LLM parse it in real-time
4. See all 5 steps execute
5. Get modified predictions with impact analysis

### 4. Run from Command Line

```bash
python3 main.py "reduce car traffic by 30% and ban construction"
```

---

## 🌐 Flask Integration (For Website)

### Start Flask Server

```bash
python3 flask_app.py
```

Server runs on `http://localhost:5000`

### API Endpoints

#### 1. Health Check
```bash
curl http://localhost:5000/api/health
```

#### 2. Get Locations
```bash
curl http://localhost:5000/api/stations
```

#### 3. Single Policy Analysis
```bash
curl -X POST http://localhost:5000/api/impact \
  -H "Content-Type: application/json" \
  -d '{
    "policy": "reduce car traffic by 30%",
    "location": "Mandir Marg",
    "lat": 28.6328,
    "lon": 77.2011
  }'
```

#### 4. Multiple Policies (Batch)
```bash
curl -X POST http://localhost:5000/api/impact/batch \
  -H "Content-Type: application/json" \
  -d '{
    "policies": [
      "reduce traffic by 30%",
      "ban construction",
      "full lockdown"
    ],
    "location": "Mandir Marg"
  }'
```

#### 5. Compare Policies
```bash
curl -X POST http://localhost:5000/api/compare \
  -H "Content-Type: application/json" \
  -d '{
    "policies": [
      "reduce traffic",
      "ban construction",
      "lockdown"
    ],
    "location": "Mandir Marg"
  }'
```

---

## 📝 Example Responses

### Successful Analysis:
```json
{
  "success": true,
  "results": [
    {
      "Forecast_Time": "2026-01-17 12:00:00",
      "Baseline_AQI": 250.0,
      "Policy_TRANSPORT": 227.5,
      "Combined_Policy_AQI": 227.5
    }
  ],
  "summary": {
    "baseline_mean_aqi": 237.5,
    "combined_policy_mean_aqi": 215.8,
    "overall_improvement_percent": 9.1,
    "overall_improvement_points": 21.7,
    "best_policy": "TRANSPORT",
    "baseline_trend": "Worsening",
    "combined_trend": "Stable"
  },
  "policies": {
    "policies": [
      {
        "id": "transport_1",
        "type": "transport",
        "intensity": 0.3,
        "reductions": {
          "pm25": 0.06,
          "no2": 0.105
        }
      }
    ]
  }
}
```

---

## 🎯 Files Modified/Created

### Core:
- ✅ **main.py** - Complete pipeline with Groq integration
- ✅ **flask_app.py** - Flask API server (4 endpoints)
- ✅ **modules/policy_impact_engine.py** - Impact analysis (bug fixed)
- ✅ **requirements.txt** - All dependencies including Groq

### Previous:
- predict.py - Original predict.py (still available)
- demo_policy_pipeline.py - Demo mode
- QUICKSTART.py - Quick test

---

## 🔌 Integration into Your Website

### Python Backend:
```python
from main import get_policy_impact

# In your backend code
result = get_policy_impact(
    user_policy_input="reduce traffic by 30%",
    location_name="Mandir Marg",
    lat=28.6328,
    lon=77.2011
)

# Returns: {"success": true, "results": [...], "summary": {...}}
```

### JavaScript Frontend (Example):
```javascript
async function analyzePolicy(policy) {
  const response = await fetch('http://localhost:5000/api/impact', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      policy: policy,
      location: "Mandir Marg"
    })
  });
  
  const data = await response.json();
  console.log("AQI Impact:", data.summary.overall_improvement_percent + "%");
  return data;
}

// Call it
analyzePolicy("reduce car traffic by 30%");
```

---

## ⚙️ How It All Works Together

### 1. Main Pipeline (main.py)

**Function**: `run_policy_pipeline(policy_input, location_name, lat, lon)`

Steps:
1. Calls Groq LLM to convert natural language → JSON policies
2. Loads LSTM model and fetches baseline AQI
3. Calls `generate_modified_predictions()` for all 5 steps
4. Saves results to `logs/api_resting_state.json`
5. Returns DataFrame + Summary

### 2. Flask Server (flask_app.py)

Wraps main.py functions:
- `/api/impact` - Single policy
- `/api/impact/batch` - Multiple policies
- `/api/compare` - Compare effectiveness
- `/api/stations` - List available locations

### 3. Policy Impact Engine (modules/policy_impact_engine.py)

Handles Steps 2-5:
- Compute impact matrix per pollutant
- Detect trends (Improving/Stable/Worsening)
- Generate modified predictions
- Create summary metrics

---

## 🧪 Testing

### Test 1: Interactive Mode
```bash
python3 main.py
# Enter: "reduce car traffic by 30%"
# Watch real-time Groq processing
```

### Test 2: CLI Mode
```bash
python3 main.py "ban construction and coal power"
```

### Test 3: Flask API
```bash
python3 flask_app.py
# Then curl endpoints from another terminal
```

### Test 4: Python Import
```python
from main import get_policy_impact
result = get_policy_impact("reduce traffic", "Mandir Marg")
print(result['summary']['overall_improvement_percent'])  # ~9%
```

---

## 📊 What Gets Output

### Console Output:
```
STEP 1: Natural Language → JSON Policies (Using Groq LLaM 3.8b)
User Input: 'reduce car traffic by 30%'
🔄 Calling Groq API (LLaM 3.8b instant)...
✓ Groq Response received
✓ Step 1 Complete: 1 policies extracted
  • TRANSPORT @ 30% intensity

STEPS 2-5: Impact Analysis & Modified Predictions
STEP 2: JSON Policies → Impact Matrix per Pollutant
✓ Step 2 Complete: Computed impact matrix

Step 3: Computing AQI change for policy 'transport_1'
  Baseline: Stable (mean: 237.5)
  Policy:   Stable (mean: 215.8)
  Change:   -9.1% reduction (-21.7 AQI points)
```

### Saved Files:
- `logs/api_resting_state.json` - Complete results with metadata

### DataFrame Output:
24 rows (72 hours) with columns:
- `Forecast_Time`
- `Baseline_AQI`
- `Policy_TRANSPORT` (or other policy types)
- `Policy_INDUSTRIAL`
- `Combined_Policy_AQI`

---

## 🔑 API Keys Setup

### Groq API

1. Go to https://console.groq.com
2. Sign up / Login
3. Create API key
4. Copy to `.env`:
```
GROQ_API_KEY=gsk_xxxxxxxxxxxxx
```

### OpenWeather API

1. Go to https://openweathermap.org/api
2. Sign up for free tier
3. Get API key
4. Copy to `.env`:
```
OPENWEATHER_API_KEY=xxxxxxxxxxxxx
```

### Fallback
If APIs fail, the system auto-generates synthetic data for demo.

---

## 🐛 Troubleshooting

### Error: "GROQ_API_KEY not set"
→ Add to .env and restart

### Error: "Module not found: groq"
→ Run: `pip install groq`

### Error: "'int' object has no attribute 'round'"
→ Already fixed in policy_impact_engine.py

### API returns 401
→ Check API keys are valid in .env

### No OpenWeather data
→ Check internet, API key, or location coordinates

---

## 📞 Quick Reference

```bash
# Install
pip install -r requirements.txt

# Setup .env
echo "GROQ_API_KEY=your_key" >> .env
echo "OPENWEATHER_API_KEY=your_key" >> .env

# Run interactive
python3 main.py

# Run with policy
python3 main.py "reduce traffic by 30%"

# Run Flask server
python3 flask_app.py

# Test API
curl http://localhost:5000/api/health
curl -X POST http://localhost:5000/api/impact -d '{"policy":"reduce traffic","location":"Mandir Marg"}'
```

---

## ✅ Status: COMPLETE & WORKING

- ✅ Groq LLM integration done
- ✅ Real-time natural language parsing
- ✅ All 5 steps implemented
- ✅ Flask API ready
- ✅ Bug fix applied
- ✅ Ready for website integration

Start with `python3 main.py` now!
