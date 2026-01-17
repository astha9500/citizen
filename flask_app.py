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
    
    POST (preferred):
      {
        "policy": "reduce car traffic by 30%",
        "location": "Mandir Marg",
        "lat": 28.6328,
        "lon": 77.2011
      }
    
    GET:
      /api/impact?policy=reduce%20traffic&location=Mandir%20Marg
    
    Returns:
      {
        "success": true,
        "results": [...],
        "summary": {...},
        "policies": {...}
      }
    """
    
    # Get parameters
    if request.method == 'POST':
        data = request.get_json()
        policy = data.get('policy')
        location = data.get('location', 'Mandir Marg')
        lat = float(data.get('lat', 28.6328))
        lon = float(data.get('lon', 77.2011))
    else:
        policy = request.args.get('policy')
        location = request.args.get('location', 'Mandir Marg')
        lat = float(request.args.get('lat', 28.6328))
        lon = float(request.args.get('lon', 77.2011))
    
    if not policy:
        return jsonify({
            "success": False,
            "error": "Missing required parameter: policy",
            "example": "policy=reduce%20car%20traffic%20by%2030%25"
        }), 400
    
    # Run pipeline
    result = get_policy_impact(policy, location_name=location, lat=lat, lon=lon)
    
    return jsonify(result)

@app.route('/api/impact/batch', methods=['POST'])
def batch_impact():
    """
    Analyze multiple policies at once
    
    POST:
      {
        "policies": [
          "reduce traffic by 30%",
          "ban construction",
          "full lockdown"
        ],
        "location": "Mandir Marg"
      }
    
    Returns:
      {
        "success": true,
        "results": [
          {"policy": "...", "success": true, "summary": {...}},
          ...
        ]
      }
    """
    
    data = request.get_json()
    policies = data.get('policies', [])
    location = data.get('location', 'Mandir Marg')
    lat = float(data.get('lat', 28.6328))
    lon = float(data.get('lon', 77.2011))
    
    if not policies:
        return jsonify({
            "success": False,
            "error": "Missing required parameter: policies (list)"
        }), 400
    
    results = []
    for policy in policies:
        result = get_policy_impact(policy, location_name=location, lat=lat, lon=lon)
        results.append({
            "policy": policy,
            "success": result["success"],
            "summary": result.get("summary"),
            "error": result.get("error")
        })
    
    return jsonify({
        "success": True,
        "results": results,
        "count": len(results)
    })

@app.route('/api/compare', methods=['POST'])
def compare_policies():
    """
    Compare multiple policies side-by-side
    
    POST:
      {
        "policies": ["reduce traffic", "ban construction", "full lockdown"],
        "location": "Mandir Marg"
      }
    
    Returns comparison metrics
    """
    
    data = request.get_json()
    policies = data.get('policies', [])
    location = data.get('location', 'Mandir Marg')
    lat = float(data.get('lat', 28.6328))
    lon = float(data.get('lon', 77.2011))
    
    if not policies:
        return jsonify({"success": False, "error": "No policies provided"}), 400
    
    comparisons = []
    for policy in policies:
        result = get_policy_impact(policy, location_name=location, lat=lat, lon=lon)
        if result["success"]:
            summary = result["summary"]
            comparisons.append({
                "policy": policy,
                "improvement_percent": summary.get("overall_improvement_percent", 0),
                "improvement_points": summary.get("overall_improvement_points", 0),
                "baseline_aqi": summary.get("baseline_mean_aqi", 0),
                "final_aqi": summary.get("combined_policy_mean_aqi", 0),
                "trend_change": f"{summary.get('baseline_trend')} → {summary.get('combined_trend')}"
            })
    
    # Sort by improvement
    comparisons.sort(key=lambda x: x["improvement_percent"], reverse=True)
    
    return jsonify({
        "success": True,
        "location": location,
        "comparison": comparisons,
        "best_policy": comparisons[0]["policy"] if comparisons else None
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
