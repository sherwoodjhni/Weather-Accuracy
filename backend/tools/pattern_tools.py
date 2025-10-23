"""
Tool for finding similar historical weather days.
"""

from typing import Dict, Any
import os
import logging
import requests
from langchain.tools import tool
import chromadb
from dotenv import load_dotenv
from pathlib import Path

# Set up logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# Load environment
load_dotenv(Path(__file__).parent.parent.parent / "env.master")

# Chroma configuration
CHROMA_API_KEY = os.getenv("CHROMA_API_KEY")
CHROMA_TENANT = os.getenv("CHROMA_TENANT")
CHROMA_DATABASE = os.getenv("CHROMA_DATABASE", "Dev")
COLLECTION_NAME = "weather_patterns"

# Cities configuration (same as weather_tools)
CITIES = {
    "new_york": {
        "name": "New York, NY",
        "latitude": 40.7128,
        "longitude": -74.0060,
        "station_id": "NYC_001",
        "timezone": "America/New_York"
    },
    "los_angeles": {
        "name": "Los Angeles, CA",
        "latitude": 34.0522,
        "longitude": -118.2437,
        "station_id": "LAX_001",
        "timezone": "America/Los_Angeles"
    }
}


def get_chroma_client():
    """Get connected Chroma client."""
    if not CHROMA_API_KEY or not CHROMA_TENANT:
        raise ValueError("Chroma credentials not configured. Set CHROMA_API_KEY and CHROMA_TENANT")
    
    client = chromadb.HttpClient(
        host="api.trychroma.com",
        port=443,
        ssl=True,
        headers={"x-chroma-token": CHROMA_API_KEY},
        tenant=CHROMA_TENANT,
        database=CHROMA_DATABASE
    )
    
    return client


def get_weather_condition(code: int) -> str:
    """Convert weather code to human-readable condition."""
    weather_codes = {
        0: "clear", 1: "clear", 2: "partly cloudy", 3: "cloudy",
        45: "fog", 48: "fog",
        51: "drizzle", 53: "drizzle", 55: "drizzle",
        56: "freezing drizzle", 57: "freezing drizzle",
        61: "rain", 63: "rain", 65: "heavy rain",
        66: "freezing rain", 67: "freezing rain",
        71: "snow", 73: "snow", 75: "heavy snow", 77: "snow",
        80: "rain showers", 81: "rain showers", 82: "heavy rain showers",
        85: "snow showers", 86: "snow showers",
        95: "thunderstorm", 96: "thunderstorm", 99: "thunderstorm"
    }
    return weather_codes.get(code, "unknown")


@tool
def find_similar_historical_days(location: str) -> Dict[str, Any]:
    """
    Find days in history that had similar weather to today.
    
    This tool shows you what days in the past had similar weather conditions to today,
    helping you understand historical weather patterns. It returns the 3 most similar
    historical weeks with their dates and conditions.
    
    Args:
        location: City name (e.g., "new_york", "los_angeles", "New York", "Los Angeles")
    
    Returns:
        Dictionary with the 3 most similar historical periods and their weather details
    
    Example:
        >>> similar_days = find_similar_historical_days("Los Angeles")
        >>> print(f"Found {len(similar_days['historical_periods'])} similar periods")
    """
    logger.info(f"find_similar_historical_days called:")
    logger.info(f"   Location: {location}")
    
    try:
        # Step 1: Normalize location
        location_key = location.lower().split(',')[0].strip().replace(" ", "_")
        
        if location_key not in CITIES:
            logger.warning(f"   Unknown location: {location}")
            return {
                "error": f"Unknown location: {location}. Available: {', '.join(CITIES.keys())}",
                "available_cities": list(CITIES.keys())
            }
        
        coords = CITIES[location_key]
        location_full_name = coords["name"]
        logger.info(f"   Full location: {location_full_name}")
        
        # Step 2: Fetch current weather
        logger.info(f"   📡 Fetching current weather...")
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": coords["latitude"],
            "longitude": coords["longitude"],
            "current": ["temperature_2m", "relative_humidity_2m", "weather_code", 
                       "surface_pressure"],
            "timezone": coords.get("timezone", "auto")  # Use city's timezone
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        current = data["current"]
        current_temp = current["temperature_2m"]
        current_humidity = current["relative_humidity_2m"]
        current_pressure = current["surface_pressure"]
        current_weather_code = current["weather_code"]
        current_condition = get_weather_condition(current_weather_code)
        
        logger.info(f"   Current: {current_temp:.1f}°C, {current_condition}, {current_humidity}% humidity")
        
        # Step 3: Search Chroma for similar patterns
        logger.info(f"   Searching for similar historical patterns...")
        
        client = get_chroma_client()
        collection = client.get_collection(name=COLLECTION_NAME)
        
        # Create a more detailed query that matches the original pattern description format
        # This emphasizes actual temperature values, not just trends
        query_text = f"""Weather pattern in {location_full_name}.
Temperature around {current_temp:.1f}°C with average near {current_temp:.1f}°C.
Pressure around {current_pressure:.1f} hPa with average near {current_pressure:.1f} hPa.
Humidity average {current_humidity:.1f}%.
Condition: {current_condition}.
"""
        
        # Filter by location AND temperature range (±1°C from current temp)
        # This ensures we find patterns with very similar actual temperatures
        temp_min = current_temp - 1.0
        temp_max = current_temp + 1.0
        
        where_filter = {
            "$and": [
                {"location_name": location_full_name},
                {"temp_mean": {"$gte": temp_min}},
                {"temp_mean": {"$lte": temp_max}}
            ]
        }
        
        logger.info(f"   Query: Temperature {current_temp:.1f}°C, filtering for {temp_min:.1f}°C to {temp_max:.1f}°C")
        
        # Query for top 3 most similar patterns within the temperature range
        results = collection.query(
            query_texts=[query_text],
            n_results=10,  # Get more candidates, we'll pick best 3
            where=where_filter,
            include=["metadatas", "documents", "distances"]
        )
        
        if not results or not results.get("ids") or not results["ids"][0]:
            logger.warning(f"   No similar patterns found")
            return {
                "error": "No similar historical patterns found",
                "location": location_full_name
            }
        
        # Step 4: Format the top 3 most similar periods
        num_results = len(results['ids'][0])
        logger.info(f"   Found {num_results} candidates within temperature range")
        
        # Take only the top 3 most similar (lowest distance)
        metadatas = results["metadatas"][0][:3]
        distances = results["distances"][0][:3]
        
        logger.info(f"   Selecting top 3 based on similarity")
        
        historical_periods = []
        for i, metadata in enumerate(metadatas):
            similarity = 1 - distances[i]
            
            period = {
                "rank": i + 1,
                "similarity_percentage": f"{round(similarity * 100)}%",
                "date_range": {
                    "start": metadata["start_date"],
                    "end": metadata["end_date"]
                },
                "season": metadata["season"],
                "conditions": {
                    "temperature": {
                        "average": round(float(metadata["temp_mean"]), 1),
                        "trend": metadata["temp_trend"],
                        "change": round(float(metadata["temp_change"]), 1)
                    },
                    "pressure": {
                        "average": round(float(metadata["pressure_mean"]), 1),
                        "trend": metadata["pressure_trend"]
                    },
                    "humidity": {
                        "average": round(float(metadata["humidity_mean"]), 1)
                    },
                    "precipitation": {
                        "total_mm": round(float(metadata["precip_total"]), 1),
                        "hours_with_rain": int(metadata["precip_hours"])
                    },
                    "dominant_condition": metadata["dominant_condition"]
                },
                "weather_stability": {
                    "condition_changes": int(metadata.get("condition_changes", 2)),
                    "description": "stable" if int(metadata.get("condition_changes", 2)) <= 1 else "variable"
                }
            }
            
            historical_periods.append(period)
        
        # Prepare current weather display (same format as other tools)
        current_weather_display = {
            "location": location_full_name,
            "current": {
                "temperature": current_temp,
                "condition": current_condition,
                "humidity": current_humidity,
                "wind_speed": None,  # Not fetched for this tool
                "pressure": current_pressure
            }
        }
        
        # Create simplified summary for agent (no detailed data)
        summary_for_agent = (
            f"Found {len(historical_periods)} similar historical periods. "
            f"Best match: {historical_periods[0]['date_range']['start']} to {historical_periods[0]['date_range']['end']} "
            f"with {historical_periods[0]['similarity_percentage']} similarity."
        )
        
        result = {
            "location": location_full_name,
            "summary": summary_for_agent,
            "match_count": len(historical_periods),
            # Display data for frontend (agent doesn't see this detail)
            "current_weather_display": current_weather_display,
            "historical_periods_display": historical_periods
        }
        
        logger.info(f"   Returning {len(historical_periods)} historical periods")
        logger.info(f"   Best match: {historical_periods[0]['date_range']['start']} to {historical_periods[0]['date_range']['end']} ({historical_periods[0]['similarity_percentage']} similar)")
        
        return result
        
    except Exception as e:
        logger.error(f"   ERROR in find_similar_historical_days!")
        logger.error(f"   Error: {str(e)}")
        import traceback
        logger.error(f"   Traceback:")
        for line in traceback.format_exc().split('\n'):
            if line.strip():
                logger.error(f"      {line}")
        return {
            "error": f"Failed to find similar days: {str(e)}",
            "location": location
        }

