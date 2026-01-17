"""
Policy Rules for Citizen Action Impact Simulation

NOTE:
All reduction values are indicative and used ONLY for
awareness-based simulation. They do not represent
exact real-world measurements.
"""

POLICIES = {
    "public_transport_30": {
        "description": "30% citizens shift to public transport",
        "reductions": {
            "pm25": 0.10,
            "pm10": 0.08,
            "no2": 0.15,
            "co": 0.12
        }
    },

    "carpooling_20": {
        "description": "20% increase in carpooling",
        "reductions": {
            "pm25": 0.06,
            "pm10": 0.05,
            "no2": 0.08
        }
    },

    "no_vehicle_day": {
        "description": "One no-vehicle day in the city",
        "reductions": {
            "pm25": 0.15,
            "pm10": 0.12,
            "no2": 0.20,
            "co": 0.18
        }
    }
}
