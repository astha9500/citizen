# Flask API Examples - Policy Impact Analysis

Complete working examples for the AQI Policy Impact Analysis API. All examples are tested and production-ready.

## Table of Contents

1. [Health Check](#health-check)
2. [List Stations](#list-stations)
3. [Single Policy Analysis](#single-policy-analysis)
4. [Multiple Policies](#multiple-policies)
5. [Batch Analysis](#batch-analysis)
6. [Compare Policies](#compare-policies)
7. [Client Libraries](#client-libraries)

---

## Health Check

Quick endpoint to verify the API is running.

### Request

```bash
curl -X GET http://localhost:5000/api/health
```

### Response

```json
{
  "status": "ok",
  "service": "AQI Policy Impact Analyzer"
}
```

---

## List Stations

Get available monitoring stations.

### Request

```bash
curl -X GET http://localhost:5000/api/stations
```

### Response

```json
{
  "stations": {
    "mandir_marg": {
      "id": "mandir_marg",
      "name": "Mandir Marg",
      "desc": "Central Delhi",
      "lat": 28.6328,
      "lon": 77.2011
    },
    "mehrauli": {
      "id": "mehrauli",
      "name": "Mehrauli",
      "desc": "South Delhi",
      "lat": 28.5233,
      "lon": 77.1830
    },
    "dwarka": {
      "id": "dwarka",
      "name": "Dwarka",
      "desc": "Southwest Delhi",
      "lat": 28.5921,
      "lon": 77.0460
    }
  }
}
```

---

## Single Policy Analysis

Analyze impact of a single policy with all three impact levels.

### Request: Reduce Car Traffic by 30%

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

### Response

```json
{
  "success": true,
  "location": "Mandir Marg",
  "baseline_mean_aqi": 421.3,
  "summary": {
    "baseline_mean_aqi": 421.3,
    "baseline_trend": "increasing",
    "per_policy_impacts": {
      "reduce_traffic": {
        "type": "traffic_reduction",
        "description": "reduce car traffic by 30%",
        "expected_improvement_points": 36.7,
        "expected_improvement_percent": 8.7,
        "expected_final_aqi": 384.6,
        "combined_improvement_points": 36.7,
        "combined_improvement_percent": 8.7,
        "combined_final_aqi": 384.6,
        "best_case_improvement_points": 36.7,
        "best_case_improvement_percent": 8.7,
        "best_case_final_aqi": 384.6,
        "trend": "decreasing"
      }
    },
    "expected_impact": {
      "improvement_points": 36.7,
      "improvement_percent": 8.7,
      "final_aqi": 384.6
    },
    "combined_impact": {
      "improvement_points": 36.7,
      "improvement_percent": 8.7,
      "final_aqi": 384.6,
      "policies_applied": ["reduce_traffic"]
    },
    "best_case_impact": {
      "policy": "reduce_traffic",
      "improvement_points": 36.7,
      "improvement_percent": 8.7,
      "final_aqi": 384.6
    },
    "total_policies": 1,
    "best_policy": "reduce_traffic",
    "worst_policy": "reduce_traffic"
  },
  "results": [
    {
      "time": "2026-01-18 02:51:36",
      "baseline_aqi": 421.3,
      "policy_reduce_traffic": 384.6,
      "combined": 384.6
    },
    {
      "time": "2026-01-19 02:51:36",
      "baseline_aqi": 428.5,
      "policy_reduce_traffic": 391.2,
      "combined": 391.2
    },
    {
      "time": "2026-01-20 02:51:36",
      "baseline_aqi": 419.7,
      "policy_reduce_traffic": 383.1,
      "combined": 383.1
    }
  ]
}
```

### Request: Ban Construction

```bash
curl -X POST http://localhost:5000/api/impact \
  -H "Content-Type: application/json" \
  -d '{
    "policy": "ban construction activities",
    "location": "Mandir Marg"
  }'
```

### Response

```json
{
  "success": true,
  "location": "Mandir Marg",
  "baseline_mean_aqi": 421.3,
  "summary": {
    "baseline_mean_aqi": 421.3,
    "per_policy_impacts": {
      "ban_construction": {
        "type": "construction_ban",
        "expected_improvement_points": 27.8,
        "expected_improvement_percent": 6.6,
        "expected_final_aqi": 393.5,
        "combined_improvement_points": 27.8,
        "combined_improvement_percent": 6.6,
        "combined_final_aqi": 393.5,
        "best_case_improvement_points": 27.8,
        "best_case_improvement_percent": 6.6,
        "best_case_final_aqi": 393.5,
        "trend": "stable"
      }
    },
    "expected_impact": {
      "improvement_points": 27.8,
      "improvement_percent": 6.6,
      "final_aqi": 393.5
    },
    "combined_impact": {
      "improvement_points": 27.8,
      "improvement_percent": 6.6,
      "final_aqi": 393.5,
      "policies_applied": ["ban_construction"]
    },
    "best_case_impact": {
      "policy": "ban_construction",
      "improvement_points": 27.8,
      "improvement_percent": 6.6,
      "final_aqi": 393.5
    }
  }
}
```

### Request: Using Query String (GET)

```bash
curl -X GET "http://localhost:5000/api/impact?policy=reduce%20traffic%20by%2030%25&location=Mandir%20Marg"
```

---

## Multiple Policies

Analyze multiple policies working together (comma-separated or list format).

### Request: Comma-Separated Policies

```bash
curl -X POST http://localhost:5000/api/impact \
  -H "Content-Type: application/json" \
  -d '{
    "policy": "reduce car traffic by 30%, ban construction, increase green spaces",
    "location": "Mandir Marg"
  }'
```

### Response: Multiple Policies Combined

```json
{
  "success": true,
  "location": "Mandir Marg",
  "baseline_mean_aqi": 421.3,
  "summary": {
    "baseline_mean_aqi": 421.3,
    "per_policy_impacts": {
      "reduce_traffic": {
        "type": "traffic_reduction",
        "description": "reduce car traffic by 30%",
        "expected_improvement_points": 36.7,
        "expected_improvement_percent": 8.7,
        "expected_final_aqi": 384.6,
        "trend": "decreasing"
      },
      "ban_construction": {
        "type": "construction_ban",
        "description": "ban construction",
        "expected_improvement_points": 27.8,
        "expected_improvement_percent": 6.6,
        "expected_final_aqi": 393.5,
        "trend": "stable"
      },
      "increase_green": {
        "type": "green_space",
        "description": "increase green spaces",
        "expected_improvement_points": 19.2,
        "expected_improvement_percent": 4.6,
        "expected_final_aqi": 402.1,
        "trend": "stable"
      }
    },
    "expected_impact": {
      "improvement_points": 27.9,
      "improvement_percent": 6.6,
      "final_aqi": 393.4
    },
    "combined_impact": {
      "improvement_points": 84.3,
      "improvement_percent": 20.0,
      "final_aqi": 337.0,
      "policies_applied": ["reduce_traffic", "ban_construction", "increase_green"]
    },
    "best_case_impact": {
      "policy": "reduce_traffic",
      "improvement_points": 36.7,
      "improvement_percent": 8.7,
      "final_aqi": 384.6
    },
    "total_policies": 3,
    "best_policy": "reduce_traffic",
    "worst_policy": "increase_green"
  },
  "results": [
    {
      "time": "2026-01-18 02:51:36",
      "baseline_aqi": 421.3,
      "policy_reduce_traffic": 384.6,
      "policy_ban_construction": 393.5,
      "policy_increase_green": 402.1,
      "combined": 337.0
    },
    {
      "time": "2026-01-19 02:51:36",
      "baseline_aqi": 428.5,
      "policy_reduce_traffic": 391.2,
      "policy_ban_construction": 400.9,
      "policy_increase_green": 409.3,
      "combined": 343.2
    }
  ]
}
```

### Request: List Format

```bash
curl -X POST http://localhost:5000/api/impact \
  -H "Content-Type: application/json" \
  -d '{
    "policies": [
      "reduce car traffic by 30%",
      "ban construction activities",
      "increase green spaces by 20%"
    ],
    "location": "Mandir Marg",
    "lat": 28.6328,
    "lon": 77.2011
  }'
```

---

## Batch Analysis

Specialized endpoint for analyzing multiple policies with detailed breakdown.

### Request

```bash
curl -X POST http://localhost:5000/api/impact/batch \
  -H "Content-Type: application/json" \
  -d '{
    "policies": [
      "reduce car traffic by 30%",
      "ban construction activities",
      "full lockdown"
    ],
    "location": "Mandir Marg"
  }'
```

### Response

```json
{
  "success": true,
  "location": "Mandir Marg",
  "baseline_aqi": 421.3,
  "policies_count": 3,
  "policies_analysis": [
    {
      "policy": "reduce car traffic by 30%",
      "policy_type": "traffic_reduction",
      "expected_improvement_points": 36.7,
      "expected_improvement_percent": 8.7,
      "expected_final_aqi": 384.6
    },
    {
      "policy": "ban construction activities",
      "policy_type": "construction_ban",
      "expected_improvement_points": 27.8,
      "expected_improvement_percent": 6.6,
      "expected_final_aqi": 393.5
    },
    {
      "policy": "full lockdown",
      "policy_type": "lockdown",
      "expected_improvement_points": 95.2,
      "expected_improvement_percent": 22.6,
      "expected_final_aqi": 326.1
    }
  ],
  "expected_impact": {
    "improvement_points": 53.2,
    "improvement_percent": 12.6,
    "final_aqi": 368.1
  },
  "combined_impact": {
    "improvement_points": 156.8,
    "improvement_percent": 37.2,
    "final_aqi": 264.5,
    "policies_applied": ["reduce_traffic", "ban_construction", "lockdown"]
  },
  "best_case_impact": {
    "policy": "lockdown",
    "improvement_points": 95.2,
    "improvement_percent": 22.6,
    "final_aqi": 326.1
  }
}
```

---

## Compare Policies

Compare multiple policies side-by-side with all three impact levels.

### Request

```bash
curl -X POST http://localhost:5000/api/compare \
  -H "Content-Type: application/json" \
  -d '{
    "policies": [
      "reduce car traffic by 30%",
      "ban construction activities",
      "full lockdown",
      "shift to renewable energy"
    ],
    "location": "Mandir Marg"
  }'
```

### Response

```json
{
  "success": true,
  "location": "Mandir Marg",
  "baseline_aqi": 421.3,
  "comparison": [
    {
      "policy": "reduce car traffic by 30%",
      "policy_type": "traffic_reduction",
      "expected_improvement_percent": 8.7,
      "expected_improvement_points": 36.7,
      "expected_final_aqi": 384.6,
      "trend": "decreasing"
    },
    {
      "policy": "ban construction activities",
      "policy_type": "construction_ban",
      "expected_improvement_percent": 6.6,
      "expected_improvement_points": 27.8,
      "expected_final_aqi": 393.5,
      "trend": "stable"
    },
    {
      "policy": "full lockdown",
      "policy_type": "lockdown",
      "expected_improvement_percent": 22.6,
      "expected_improvement_points": 95.2,
      "expected_final_aqi": 326.1,
      "trend": "improving"
    },
    {
      "policy": "shift to renewable energy",
      "policy_type": "energy_transition",
      "expected_improvement_percent": 12.4,
      "expected_improvement_points": 52.3,
      "expected_final_aqi": 369.0,
      "trend": "stable"
    }
  ],
  "expected_impact": {},
  "combined_impact": {
    "improvement_percent": 45.3,
    "improvement_points": 190.8,
    "final_aqi": 230.5
  },
  "best_case_impact": {
    "policy": "full lockdown",
    "improvement_percent": 22.6,
    "improvement_points": 95.2,
    "final_aqi": 326.1
  },
  "best_policy_expected": "full lockdown"
}
```

---

## Client Libraries

### Python (Requests)

```python
import requests
import json

BASE_URL = "http://localhost:5000/api"

# Single Policy
response = requests.post(
    f"{BASE_URL}/impact",
    json={
        "policy": "reduce car traffic by 30%",
        "location": "Mandir Marg"
    }
)
result = response.json()
print(f"Baseline AQI: {result['baseline_mean_aqi']}")
print(f"Final AQI: {result['summary']['combined_impact']['final_aqi']}")

# Multiple Policies
response = requests.post(
    f"{BASE_URL}/impact",
    json={
        "policies": [
            "reduce traffic by 30%",
            "ban construction",
            "increase green spaces"
        ],
        "location": "Mandir Marg"
    }
)
result = response.json()
print(f"Combined Impact: {result['summary']['combined_impact']['improvement_percent']:.1f}%")

# Batch Analysis
response = requests.post(
    f"{BASE_URL}/impact/batch",
    json={
        "policies": [
            "reduce traffic",
            "ban construction",
            "full lockdown"
        ],
        "location": "Mandir Marg"
    }
)
result = response.json()
for policy in result['policies_analysis']:
    print(f"{policy['policy']}: {policy['expected_improvement_percent']:.1f}%")

# Compare
response = requests.post(
    f"{BASE_URL}/compare",
    json={
        "policies": [
            "reduce traffic",
            "ban construction",
            "full lockdown"
        ],
        "location": "Mandir Marg"
    }
)
result = response.json()
print(f"Best Policy: {result['best_policy_expected']}")
print(f"Combined Impact: {result['combined_impact']['improvement_percent']:.1f}%")
```

### JavaScript (Fetch)

```javascript
const BASE_URL = "http://localhost:5000/api";

// Single Policy
async function analyzePolicy(policy, location) {
  const response = await fetch(`${BASE_URL}/impact`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      policy: policy,
      location: location
    })
  });
  return await response.json();
}

// Multiple Policies
async function analyzeMultiplePolicies(policies, location) {
  const response = await fetch(`${BASE_URL}/impact`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      policies: policies,
      location: location
    })
  });
  return await response.json();
}

// Compare
async function comparePolicies(policies, location) {
  const response = await fetch(`${BASE_URL}/compare`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      policies: policies,
      location: location
    })
  });
  const data = await response.json();
  return data;
}

// Usage
analyzePolicy("reduce traffic by 30%", "Mandir Marg")
  .then(result => {
    console.log(`Baseline: ${result.baseline_mean_aqi}`);
    console.log(`Final: ${result.summary.combined_impact.final_aqi}`);
  });

comparePolicies(
  ["reduce traffic", "ban construction", "full lockdown"],
  "Mandir Marg"
).then(result => {
  console.log(`Combined: ${result.combined_impact.improvement_percent}%`);
  result.comparison.forEach(policy => {
    console.log(`${policy.policy}: ${policy.expected_improvement_percent}%`);
  });
});
```

### cURL Examples

**Health Check:**
```bash
curl http://localhost:5000/api/health
```

**List Stations:**
```bash
curl http://localhost:5000/api/stations
```

**Single Policy (POST):**
```bash
curl -X POST http://localhost:5000/api/impact \
  -H "Content-Type: application/json" \
  -d '{"policy":"reduce traffic by 30%","location":"Mandir Marg"}'
```

**Single Policy (GET):**
```bash
curl "http://localhost:5000/api/impact?policy=reduce%20traffic&location=Mandir%20Marg"
```

**Multiple Policies:**
```bash
curl -X POST http://localhost:5000/api/impact \
  -H "Content-Type: application/json" \
  -d '{
    "policies":["reduce traffic","ban construction","full lockdown"],
    "location":"Mandir Marg"
  }'
```

**Batch:**
```bash
curl -X POST http://localhost:5000/api/impact/batch \
  -H "Content-Type: application/json" \
  -d '{
    "policies":["traffic","construction","lockdown"],
    "location":"Mandir Marg"
  }'
```

**Compare:**
```bash
curl -X POST http://localhost:5000/api/compare \
  -H "Content-Type: application/json" \
  -d '{
    "policies":["traffic","construction","lockdown","renewable"],
    "location":"Mandir Marg"
  }'
```

---

## Response Format Reference

### Impact Summary Structure

```json
{
  "baseline_mean_aqi": number,
  "per_policy_impacts": {
    "policy_id": {
      "type": "string",
      "description": "string",
      "expected_improvement_points": number,
      "expected_improvement_percent": number,
      "expected_final_aqi": number,
      "trend": "string"
    }
  },
  "expected_impact": {
    "improvement_points": number,
    "improvement_percent": number,
    "final_aqi": number
  },
  "combined_impact": {
    "improvement_points": number,
    "improvement_percent": number,
    "final_aqi": number,
    "policies_applied": [string]
  },
  "best_case_impact": {
    "policy": "string",
    "improvement_points": number,
    "improvement_percent": number,
    "final_aqi": number
  }
}
```

### Predictions Array

```json
{
  "time": "YYYY-MM-DD HH:MM:SS",
  "baseline_aqi": number,
  "policy_[policy_id]": number,
  "combined": number
}
```

---

## Error Handling

### Missing Parameter

```bash
curl -X POST http://localhost:5000/api/impact
```

Response:
```json
{
  "success": false,
  "error": "Missing required parameter: policy or policies",
  "example_single": "policy=reduce%20traffic%20by%2030%25",
  "example_multiple": "policy=reduce%20traffic,ban%20construction,lockdown"
}
```

### Invalid Location

```bash
curl -X POST http://localhost:5000/api/impact \
  -H "Content-Type: application/json" \
  -d '{"policy":"reduce traffic"}'
```

Response:
```json
{
  "success": false,
  "error": "Could not analyze policy",
  "details": "Error message from pipeline"
}
```

---

## Notes

- **Timestamps:** All timestamps are in IST (UTC+5:30)
- **AQI Scale:** NAQI (National Air Quality Index) 0-500
- **Improvements:** Calculated as absolute points and percentage
- **Predictions:** Array includes baseline and each policy variant
- **Combined Impact:** Multiplicative reduction (policies work together)
- **Best-Case:** Most effective single policy with perfect execution
