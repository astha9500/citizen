#!/usr/bin/env python3
"""
FLASK INTEGRATION - Policy Impact API Server

Ready to use with any frontend framework.
No UI included - just working backend code.

Usage:
  pip install flask flask-cors
  python3 flask_app.py
  
Then hit:
  POST http://localhost:5000/api/analyze
  GET  http://localhost:5000/api/locations
  POST http://localhost:5000/api/analyze-batch
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import sys
import os

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

from main import get_policy_impact, STATIONS

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# ============================================================================
# ROUTES
# ============================================================================

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({"status": "ok", "service": "AQI Policy Impact Analyzer"})

@app.route('/api/stations', methods=['GET'])
def list_stations():
    """Get available stations"""
    stations = {
        k: {
            "id": k,
            "name": v["name"],
            "desc": v["desc"],
            "lat": v["lat"],
            "lon": v["lon"]
        } for k, v in STATIONS.items()
    }
    return jsonify({"stations": stations})

@app.route('/api/impact', methods=['POST', 'GET'])
def get_impact():
    """
    Get policy impact analysis
    
    Supports SINGLE or MULTIPLE comma-separated policies
    
    POST (preferred):
      Single policy:
      {
        "policy": "reduce car traffic by 30%",
        "location": "Mandir Marg",
        "lat": 28.6328,
        "lon": 77.2011
      }
      
      Multiple policies (list):
      {
        "policies": ["reduce traffic by 30%", "ban construction", "lockdown"],
        "location": "Mandir Marg"
      }
      
      Or comma-separated string:
      {
        "policy": "reduce traffic by 30%, ban construction, lockdown",
        "location": "Mandir Marg"
      }
    
    GET:
      /api/impact?policy=reduce%20traffic%20by%2030%25&location=Mandir%20Marg
      /api/impact?policies=reduce%20traffic,ban%20construction&location=Mandir%20Marg
    
    Returns:
      {
        "success": true,
        "results": [...],
        "summary": {
          "baseline_mean_aqi": float,
          "per_policy_impacts": {policy_id: {...}},
          "expected_impact": {improvement_points, improvement_percent, final_aqi},
          "combined_impact": {improvement_points, improvement_percent, final_aqi},
          "best_case_impact": {policy, improvement_points, improvement_percent, final_aqi}
        },
        "policies": {...}
      }
    """
    
    # Get parameters
    if request.method == 'POST':
        data = request.get_json() or {}
        
        # Support both "policy" (single/comma-separated) and "policies" (list)
        policy = data.get('policy')
        policies = data.get('policies')
        
        if policies and isinstance(policies, list):
            # Convert list to comma-separated string
            policy = ', '.join(policies)
        
        location = data.get('location', 'Mandir Marg')
        lat = float(data.get('lat', 28.6328))
        lon = float(data.get('lon', 77.2011))
    else:
        policy = request.args.get('policy')
        policies = request.args.get('policies')  # Comma-separated
        
        if not policy and policies:
            policy = policies
        
        location = request.args.get('location', 'Mandir Marg')
        lat = float(request.args.get('lat', 28.6328))
        lon = float(request.args.get('lon', 77.2011))
    
    if not policy:
        return jsonify({
            "success": False,
            "error": "Missing required parameter: policy or policies",
            "example_single": "policy=reduce%20traffic%20by%2030%25",
            "example_multiple": "policy=reduce%20traffic,ban%20construction,lockdown"
        }), 400
    
    # Run pipeline
    result = get_policy_impact(policy, location_name=location, lat=lat, lon=lon)
    
    return jsonify(result)

@app.route('/api/impact/batch', methods=['POST'])
def batch_impact():
    """
    Analyze multiple policies at once - RECOMMENDED for comparing multiple policies
    
    POST:
      {
        "policies": [
          "reduce traffic by 30%",
          "ban construction",
          "full lockdown"
        ],
        "location": "Mandir Marg",
        "lat": 28.6328,
        "lon": 77.2011
      }
    
    Returns impact breakdown for each policy:
      {
        "success": true,
        "location": "Mandir Marg",
        "baseline_aqi": 250.0,
        "policies_analysis": [
          {
            "policy": "reduce traffic by 30%",
            "expected_improvement_points": 15.2,
            "expected_improvement_percent": 6.1,
            "expected_final_aqi": 234.8,
            "combined_improvement_points": 18.5,
            "combined_improvement_percent": 7.4,
            "best_case_improvement_points": 22.1,
            "best_case_improvement_percent": 8.8
          },
          ...
        ]
      }
    """
    
    data = request.get_json() or {}
    policies = data.get('policies', [])
    location = data.get('location', 'Mandir Marg')
    lat = float(data.get('lat', 28.6328))
    lon = float(data.get('lon', 77.2011))
    
    if not policies:
        return jsonify({
            "success": False,
            "error": "Missing required parameter: policies (list of strings)"
        }), 400
    
    # Analyze together (as one batch) to get combined metrics
    policy_string = ", ".join(policies)
    result = get_policy_impact(policy_string, location_name=location, lat=lat, lon=lon)
    
    if not result["success"]:
        return jsonify(result), 400
    
    summary = result.get("summary", {})
    per_policy = summary.get("per_policy_impacts", {})
    
    # Build detailed breakdown
    policies_analysis = []
    for policy_id, impact_data in per_policy.items():
        policies_analysis.append({
            "policy": impact_data.get("description", impact_data.get("type", policy_id)),
            "policy_type": impact_data.get("type"),
            "expected_improvement_points": impact_data.get("expected_improvement_points", 0),
            "expected_improvement_percent": impact_data.get("expected_improvement_percent", 0),
            "expected_final_aqi": impact_data.get("expected_final_aqi", 0)
        })
    
    return jsonify({
        "success": True,
        "location": location,
        "baseline_aqi": summary.get("baseline_mean_aqi"),
        "policies_count": len(policies),
        "policies_analysis": policies_analysis,
        "expected_impact": summary.get("expected_impact"),
        "combined_impact": summary.get("combined_impact"),
        "best_case_impact": summary.get("best_case_impact")
    })

@app.route('/api/compare', methods=['POST'])
def compare_policies():
    """
    Compare multiple policies side-by-side with all three impact levels
    
    POST:
      {
        "policies": ["reduce traffic", "ban construction", "full lockdown"],
        "location": "Mandir Marg",
        "lat": 28.6328,
        "lon": 77.2011
      }
    
    Returns comparison with:
    - Expected impact (average)
    - Combined impact (collaborative)
    - Best-case impact (perfect execution)
    
    Response:
      {
        "success": true,
        "location": "Mandir Marg",
        "baseline_aqi": 250.0,
        "comparison": [
          {
            "policy": "reduce traffic",
            "expected_improvement_percent": 6.1,
            "expected_final_aqi": 234.8,
            "combined_improvement_percent": 7.4,
            "best_case_improvement_percent": 8.8,
            "trend_change": "Stable → Stable"
          },
          ...
        ],
        "best_policy_expected": "reduce traffic",
        "best_policy_combined": "ban construction",
        "best_policy_best_case": "lockdown"
      }
    """
    
    data = request.get_json() or {}
    policies = data.get('policies', [])
    location = data.get('location', 'Mandir Marg')
    lat = float(data.get('lat', 28.6328))
    lon = float(data.get('lon', 77.2011))
    
    if not policies:
        return jsonify({"success": False, "error": "No policies provided"}), 400
    
    # Analyze all together to get combined metrics
    policy_string = ", ".join(policies)
    result = get_policy_impact(policy_string, location_name=location, lat=lat, lon=lon)
    
    if not result["success"]:
        return jsonify(result), 400
    
    summary = result.get("summary", {})
    per_policy = summary.get("per_policy_impacts", {})
    
    comparisons = []
    best_expected = (None, 0)
    best_combined = (None, 0)
    best_case = (None, 0)
    
    for policy_id, impact_data in per_policy.items():
        policy_name = impact_data.get("description", impact_data.get("type", policy_id))
        expected_pct = impact_data.get("expected_improvement_percent", 0)
        
        comparison = {
            "policy": policy_name,
            "policy_type": impact_data.get("type"),
            "expected_improvement_percent": expected_pct,
            "expected_improvement_points": impact_data.get("expected_improvement_points", 0),
            "expected_final_aqi": impact_data.get("expected_final_aqi", 0),
            "trend": impact_data.get("trend", "Unknown")
        }
        
        comparisons.append(comparison)
        
        # Track best in each category
        if expected_pct > best_expected[1]:
            best_expected = (policy_name, expected_pct)
    
    # Add combined and best-case from summary
    combined = summary.get("combined_impact", {})
    best_case_summary = summary.get("best_case_impact", {})
    
    return jsonify({
        "success": True,
        "location": location,
        "baseline_aqi": summary.get("baseline_mean_aqi"),
        "comparison": comparisons,
        "expected_impact": combined.get("expected_impact", {}),
        "combined_impact": {
            "improvement_percent": combined.get("improvement_percent", 0),
            "improvement_points": combined.get("improvement_points", 0),
            "final_aqi": combined.get("final_aqi", 0)
        },
        "best_case_impact": {
            "policy": best_case_summary.get("policy", "N/A"),
            "improvement_percent": best_case_summary.get("improvement_percent", 0),
            "improvement_points": best_case_summary.get("improvement_points", 0),
            "final_aqi": best_case_summary.get("final_aqi", 0)
        },
        "best_policy_expected": best_expected[0] if best_expected[0] else None
    })

# ============================================================================
# ERROR HANDLING
# ============================================================================

@app.errorhandler(400)
def bad_request(e):
    return jsonify({"success": False, "error": str(e.description)}), 400

@app.errorhandler(500)
def internal_error(e):
    return jsonify({"success": False, "error": "Internal server error"}), 500

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*80)
    print("🚀 Starting AQI Policy Impact Flask Server")
    print("="*80)
    print("\nEndpoints:")
    print("  GET    /api/health")
    print("  GET    /api/stations")
    print("  POST   /api/impact              - Single policy analysis")
    print("  GET    /api/impact?policy=X&location=Y")
    print("  POST   /api/impact/batch        - Multiple policies")
    print("  POST   /api/compare             - Compare policies")
    print("\nRunning on http://localhost:5000\n")
    print("="*80 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
    print("\nAvailable Endpoints:")
    print("  GET   /api/health                    - Health check")
    print("  GET   /api/stations                  - List available stations")
    print("  POST  /api/impact                    - Get policy impact")
    print("  POST  /api/impact/batch              - Analyze multiple policies")
    print("  POST  /api/compare                   - Compare policies side-by-side")
    print("\nStarting server on http://localhost:5000")
    print("="*80 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
