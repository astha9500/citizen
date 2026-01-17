"""
LLM-based Natural Language → JSON Policy Converter
Converts user input like "reduce car traffic by 30%" into structured policy format
"""
import json
import re
from typing import Dict, List, Any
from modules.logger_config import setup_app_logger

log = setup_app_logger("PolicyConverter")

# Policy taxonomy with reduction factors per pollutant
POLICY_TEMPLATES = {
    "transport": {
        "description": "Reduce vehicle emissions via transit incentives or restrictions",
        "reduction_factors": {"pm25": 0.20, "pm10": 0.18, "no2": 0.35, "o3": 0.05, "so2": 0.10}
    },
    "industrial": {
        "description": "Cap industrial emissions via stricter limits",
        "reduction_factors": {"pm25": 0.25, "pm10": 0.30, "no2": 0.15, "o3": 0.10, "so2": 0.40}
    },
    "construction": {
        "description": "Halt non-essential construction activities",
        "reduction_factors": {"pm25": 0.35, "pm10": 0.40, "no2": 0.05, "o3": 0.02, "so2": 0.05}
    },
    "power": {
        "description": "Switch to cleaner energy sources or reduce demand",
        "reduction_factors": {"pm25": 0.15, "pm10": 0.12, "no2": 0.25, "o3": 0.08, "so2": 0.50}
    },
    "agricultural": {
        "description": "Ban stubble burning and open burning",
        "reduction_factors": {"pm25": 0.30, "pm10": 0.35, "no2": 0.10, "o3": 0.05, "so2": 0.15}
    },
    "vehicle_restriction": {
        "description": "Odd-even rule or vehicle ban by type",
        "reduction_factors": {"pm25": 0.15, "pm10": 0.12, "no2": 0.30, "o3": 0.08, "so2": 0.08}
    },
    "lockdown": {
        "description": "Movement restrictions and industrial shutdown",
        "reduction_factors": {"pm25": 0.45, "pm10": 0.40, "no2": 0.50, "o3": 0.15, "so2": 0.35}
    }
}

def extract_policy_intent(user_input: str) -> List[Dict[str, Any]]:
    """
    Parse natural language user input and extract policy intents.
    Returns list of policies with extracted modifiers.
    
    Examples:
        "reduce car traffic by 30%" -> [{"type": "transport", "intensity": 0.30, ...}]
        "stop construction and ban cars" -> [{"type": "construction", ...}, {"type": "vehicle_restriction", ...}]
    """
    user_input = user_input.lower().strip()
    policies = []
    
    log.info(f"Parsing user input: '{user_input}'")
    
    # Keyword mappings to policy types
    keyword_map = {
        "transport|traffic|car|vehicle|commute|transit|bus|train": "transport",
        "industrial|factory|coal|emission|plant": "industrial",
        "construction|build|demolish|concrete": "construction",
        "power|energy|electricity|generator|coal": "power",
        "stubble|agricultural|burn|crop": "agricultural",
        "odd.even|vehicle.ban|restrict": "vehicle_restriction",
        "lockdown|lockdown|shutdown|restrict|movement|ban": "lockdown"
    }
    
    # Extract intensity modifier (e.g., "by 30%", "50% reduction")
    intensity_match = re.search(r'(\d+)\s*%', user_input)
    intensity = float(intensity_match.group(1)) / 100 if intensity_match else 1.0
    intensity = min(intensity, 1.0)  # Cap at 100%
    
    # Match policies by keywords
    matched_types = set()
    for keywords, policy_type in keyword_map.items():
        if re.search(keywords, user_input):
            matched_types.add(policy_type)
    
    # If no specific match, try generic intent
    if not matched_types:
        if any(word in user_input for word in ["air quality", "pollution", "aqi", "reduce all", "improve air"]):
            matched_types.add("transport")  # Default policy
            matched_types.add("industrial")
    
    # Build policy objects with user-specified intensity
    for policy_type in matched_types:
        if policy_type in POLICY_TEMPLATES:
            policy_obj = {
                "type": policy_type,
                "description": POLICY_TEMPLATES[policy_type]["description"],
                "user_intensity": intensity,
                "base_reductions": POLICY_TEMPLATES[policy_type]["reduction_factors"],
                "final_reductions": {}
            }
            
            # Apply intensity modifier to base reductions
            for pollutant, base_reduction in POLICY_TEMPLATES[policy_type]["reduction_factors"].items():
                policy_obj["final_reductions"][pollutant] = min(base_reduction * intensity, 1.0)
            
            policies.append(policy_obj)
            log.info(f"Added policy: {policy_type} (intensity: {intensity:.0%})")
    
    if not policies:
        log.warning("No policies matched user input. Returning empty list.")
    
    return policies

def convert_to_standard_format(policies: List[Dict]) -> Dict[str, Any]:
    """
    Convert extracted policies to standard JSON format for impact engine.
    
    Output format:
    {
        "metadata": {...},
        "policies": [
            {
                "id": "transport_1",
                "type": "transport",
                "intensity": 0.3,
                "reductions": {"pm25": 0.20, ...}
            }
        ]
    }
    """
    formatted = {
        "metadata": {
            "num_policies": len(policies),
            "policy_types": list(set(p["type"] for p in policies))
        },
        "policies": []
    }
    
    for i, policy in enumerate(policies):
        formatted_policy = {
            "id": f"{policy['type']}_{i+1}",
            "type": policy["type"],
            "description": policy["description"],
            "intensity": policy["user_intensity"],
            "reductions": policy["final_reductions"]
        }
        formatted["policies"].append(formatted_policy)
    
    log.info(f"Converted {len(policies)} policies to standard format")
    return formatted

def nlp_to_json_policy(user_input: str) -> Dict[str, Any]:
    """
    End-to-end: Natural Language → Standard JSON Policy Format
    """
    log.info("=" * 60)
    log.info("STEP 1: LLM Natural Language → JSON Policy Format")
    log.info("=" * 60)
    
    policies = extract_policy_intent(user_input)
    json_policies = convert_to_standard_format(policies)
    
    log.info(f"Result: {len(json_policies['policies'])} policies extracted")
    return json_policies

if __name__ == "__main__":
    # Test examples
    examples = [
        "reduce car traffic by 30%",
        "ban all construction",
        "stop factories and lock down movement",
        "improve air quality",
        "50% reduction in vehicle use"
    ]
    
    for example in examples:
        result = nlp_to_json_policy(example)
        print(f"\nInput: {example}")
        print(f"Output: {json.dumps(result, indent=2)}")
