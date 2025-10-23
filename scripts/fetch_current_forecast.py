#!/usr/bin/env python3
"""
Fetch current weather and forecasts from Open-Meteo API.

Open-Meteo provides:
- Current weather (updated hourly, ~1 hour delay)
- 7-day forecasts
- Completely free, no API key needed

We'll use this for both "current" conditions and forecast data.
"""

import os
import json
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, List

# Cities to fetch data for
CITIES = {
    "new_york": {
        "name": "New York, NY",
        "latitude": 40.7128,
        "longitude": -73.9654,
        "timezone": "America/New_York"
    },
    "los_angeles": {
        "name": "Los Angeles, CA",
        "latitude": 34.0522,
        "longitude": -118.2437,
        "timezone": "America/Los_Angeles"
    }
}

# Weather variables to fetch
CURRENT_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "precipitation",
    "weather_code",
    "cloud_cover",
    "pressure_msl",
    "wind_speed_10m",
    "wind_direction_10m"
]

HOURLY_FORECAST_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation_probability",
    "precipitation",
    "weather_code",
    "pressure_msl",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m"
]

# Output directory
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "current_weather"


def fetch_current_and_forecast(city_id: str, city_data: Dict) -> Dict:
    """
    Fetch current weather and forecast for a city.
    
    Args:
        city_id: City identifier
        city_data: Dictionary with city information
        
    Returns:
        Dictionary with current weather and forecast data
    """
    print(f"\n📍 Fetching data for {city_data['name']}...")
    
    # Open-Meteo Forecast API
    base_url = "https://api.open-meteo.com/v1/forecast"
    
    params = {
        "latitude": city_data["latitude"],
        "longitude": city_data["longitude"],
        "current": ",".join(CURRENT_VARIABLES),
        "hourly": ",".join(HOURLY_FORECAST_VARIABLES),
        "timezone": city_data["timezone"],
        "forecast_days": 7  # 7-day forecast
    }
    
    try:
        print(f"   Making API request...")
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        # Add metadata
        data["city_id"] = city_id
        data["city_name"] = city_data["name"]
        data["fetch_timestamp"] = datetime.now().isoformat()
        
        # Print current conditions
        if "current" in data:
            current = data["current"]
            print(f"    Current conditions:")
            print(f"      Time: {current.get('time')}")
            print(f"      Temperature: {current.get('temperature_2m')}°C")
            print(f"      Humidity: {current.get('relative_humidity_2m')}%")
            print(f"      Weather: {get_weather_condition_name(current.get('weather_code', 0))}")
        
        # Print forecast info
        if "hourly" in data:
            hourly = data["hourly"]
            num_hours = len(hourly.get("time", []))
            print(f"    Forecast: {num_hours} hours ahead")
        
        return data
        
    except requests.exceptions.RequestException as e:
        print(f"    Error fetching data: {e}")
        return None


def get_weather_condition_name(code: int) -> str:
    """Convert WMO weather code to human-readable name."""
    conditions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail"
    }
    return conditions.get(code, f"Unknown ({code})")


def save_to_json(data: Dict, city_id: str):
    """Save current weather and forecast to JSON file."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{city_id}_current_{timestamp}.json"
    filepath = OUTPUT_DIR / filename
    
    print(f"    Saving to {filepath}...")
    
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        file_size = filepath.stat().st_size / 1024  # KB
        print(f"    Saved successfully ({file_size:.1f} KB)")
        
        return filepath
        
    except Exception as e:
        print(f"    Error saving file: {e}")
        return None


def compare_with_historical(city_id: str, current_data: Dict):
    """
    Compare current conditions with historical averages.
    (This will be more useful once we have patterns in the database)
    """
    if not current_data or "current" not in current_data:
        return
    
    current = current_data["current"]
    temp = current.get("temperature_2m")
    
    print(f"\n    Quick Analysis:")
    print(f"      Current temp: {temp}°C")
    
    # We'll expand this once we have historical patterns loaded
    # For now, just show the data
    if temp is not None:
        if temp < 0:
            print(f"      ❄  Below freezing")
        elif temp > 30:
            print(f"       Hot weather")
        else:
            print(f"      🌡  Moderate temperature")


def main():
    """Main execution function."""
    print("=" * 70)
    print("  Current Weather & Forecast Fetcher (Open-Meteo)")
    print("=" * 70)
    print(f"\n🌍 Cities: {len(CITIES)}")
    print(f"📡 Source: Open-Meteo Forecast API (Free, no API key)")
    print(f"⏱  Update frequency: Hourly (~1 hour delay)")
    print(f"🔮 Forecast: 7 days ahead")
    print(f" Output Directory: {OUTPUT_DIR}")
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    results = []
    
    # Fetch data for each city
    for city_id, city_data in CITIES.items():
        print("\n" + "-" * 70)
        
        # Fetch current and forecast
        data = fetch_current_and_forecast(city_id, city_data)
        
        if data:
            # Save to file
            filepath = save_to_json(data, city_id)
            
            if filepath:
                results.append({
                    "city_id": city_id,
                    "city_name": city_data["name"],
                    "filepath": str(filepath),
                    "success": True,
                    "current_temp": data.get("current", {}).get("temperature_2m"),
                    "fetch_time": data.get("fetch_timestamp")
                })
                
                # Quick analysis
                compare_with_historical(city_id, data)
        else:
            results.append({
                "city_id": city_id,
                "city_name": city_data["name"],
                "success": False
            })
    
    # Print summary
    print("\n" + "=" * 70)
    print(" FETCH SUMMARY")
    print("=" * 70)
    
    successful = sum(1 for r in results if r["success"])
    print(f"\n Successfully fetched: {successful}/{len(CITIES)} cities")
    
    for result in results:
        if result["success"]:
            print(f"\n📍 {result['city_name']}")
            print(f"   Current temp: {result.get('current_temp')}°C")
            print(f"   Fetch time: {result.get('fetch_time')}")
    
    print("\n Note: Open-Meteo updates hourly with ~1 hour delay")
    print("   This is perfect for our use case - we treat the most recent")
    print("   hour as 'current' conditions and use the forecast for predictions.")
    
    print("\n Data fetch complete!")
    print("\n Next steps:")
    print("   1. Load historical data: python scripts/load_historical_to_mongo.py")
    print("   2. Create patterns: python scripts/create_weather_patterns.py")
    print("   3. Compare forecasts with patterns for accuracy predictions!")


if __name__ == "__main__":
    main()

