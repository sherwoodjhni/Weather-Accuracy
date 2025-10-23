#!/usr/bin/env python3
"""
Fetch historical weather data from Open-Meteo API.

This script downloads historical weather data for specified cities
and saves it to JSON files for later processing.

Open-Meteo API: https://open-meteo.com/en/docs/historical-weather-api
- Free, unlimited usage
- No API key required
- Hourly data back to 1940
"""

import os
import json
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List
import time

# Cities to fetch data for
CITIES = {
    "new_york": {
        "name": "New York, NY",
        "latitude": 40.7128,
        "longitude": -73.9654,
        "timezone": "America/New_York",
        "elevation": 10
    },
    "los_angeles": {
        "name": "Los Angeles, CA",
        "latitude": 34.0522,
        "longitude": -118.2437,
        "timezone": "America/Los_Angeles",
        "elevation": 71
    }
}

# Date range for historical data (10 years)
START_DATE = "2015-01-01"
END_DATE = "2024-12-31"

# Weather variables to fetch
HOURLY_VARIABLES = [
    "temperature_2m",           # Temperature at 2 meters (°C)
    "relative_humidity_2m",     # Relative humidity (%)
    "pressure_msl",             # Mean sea level pressure (hPa)
    "wind_speed_10m",          # Wind speed at 10 meters (km/h)
    "wind_direction_10m",      # Wind direction (degrees)
    "precipitation",           # Precipitation (mm)
    "weather_code",            # Weather condition code
    "cloud_cover",             # Cloud cover (%)
    "visibility",              # Visibility (meters)
]

# Output directory
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "historical_weather"


def fetch_weather_data(city_id: str, city_data: Dict) -> Dict:
    """
    Fetch historical weather data for a city from Open-Meteo API.
    
    Args:
        city_id: City identifier (e.g., 'new_york')
        city_data: Dictionary with city information
        
    Returns:
        Dictionary with weather data
    """
    print(f"\n📍 Fetching data for {city_data['name']}...")
    print(f"   Coordinates: {city_data['latitude']}, {city_data['longitude']}")
    print(f"   Date range: {START_DATE} to {END_DATE}")
    
    # Build API URL
    base_url = "https://archive-api.open-meteo.com/v1/archive"
    
    params = {
        "latitude": city_data["latitude"],
        "longitude": city_data["longitude"],
        "start_date": START_DATE,
        "end_date": END_DATE,
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": city_data["timezone"]
    }
    
    try:
        # Make API request
        print(f"   Making API request...")
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        # Add city metadata
        data["city_id"] = city_id
        data["city_name"] = city_data["name"]
        data["city_timezone"] = city_data["timezone"]
        data["city_elevation"] = city_data["elevation"]
        data["fetch_timestamp"] = datetime.now().isoformat()
        
        # Calculate statistics
        if "hourly" in data:
            hourly_data = data["hourly"]
            num_records = len(hourly_data.get("time", []))
            print(f"    Fetched {num_records:,} hourly records")
            
            # Show sample data
            if num_records > 0:
                first_temp = hourly_data.get("temperature_2m", [None])[0]
                last_temp = hourly_data.get("temperature_2m", [None])[-1]
                print(f"   Sample: First temp = {first_temp}°C, Last temp = {last_temp}°C")
        
        return data
        
    except requests.exceptions.RequestException as e:
        print(f"    Error fetching data: {e}")
        return None


def save_to_json(data: Dict, city_id: str):
    """
    Save weather data to JSON file.
    
    Args:
        data: Weather data dictionary
        city_id: City identifier
    """
    # Create output directory if it doesn't exist
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Generate filename
    filename = f"{city_id}_{START_DATE}_to_{END_DATE}.json"
    filepath = OUTPUT_DIR / filename
    
    print(f"    Saving to {filepath}...")
    
    try:
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Get file size
        file_size = filepath.stat().st_size
        size_mb = file_size / (1024 * 1024)
        print(f"    Saved successfully ({size_mb:.2f} MB)")
        
        return filepath
        
    except Exception as e:
        print(f"    Error saving file: {e}")
        return None


def get_weather_condition_name(code: int) -> str:
    """
    Convert WMO weather code to human-readable name.
    
    WMO Weather interpretation codes (WW):
    https://open-meteo.com/en/docs
    """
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


def generate_summary(data: Dict) -> Dict:
    """
    Generate summary statistics for the fetched data.
    
    Args:
        data: Weather data dictionary
        
    Returns:
        Summary statistics dictionary
    """
    if not data or "hourly" not in data:
        return {}
    
    hourly = data["hourly"]
    
    summary = {
        "city": data.get("city_name"),
        "total_records": len(hourly.get("time", [])),
        "date_range": {
            "start": hourly.get("time", [None])[0],
            "end": hourly.get("time", [None])[-1]
        }
    }
    
    # Temperature statistics
    temps = [t for t in hourly.get("temperature_2m", []) if t is not None]
    if temps:
        summary["temperature"] = {
            "min": min(temps),
            "max": max(temps),
            "avg": sum(temps) / len(temps)
        }
    
    # Precipitation statistics
    precip = [p for p in hourly.get("precipitation", []) if p is not None and p > 0]
    if precip:
        summary["precipitation"] = {
            "total_hours_with_rain": len(precip),
            "total_mm": sum(precip),
            "max_hourly_mm": max(precip)
        }
    
    return summary


def main():
    """Main execution function."""
    print("=" * 70)
    print("  Historical Weather Data Fetcher")
    print("=" * 70)
    print(f"\n📅 Date Range: {START_DATE} to {END_DATE}")
    print(f"🌍 Cities: {len(CITIES)}")
    print(f" Variables: {len(HOURLY_VARIABLES)}")
    print(f" Output Directory: {OUTPUT_DIR}")
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    results = []
    summaries = []
    
    # Fetch data for each city
    for city_id, city_data in CITIES.items():
        print("\n" + "-" * 70)
        
        # Fetch data
        data = fetch_weather_data(city_id, city_data)
        
        if data:
            # Save to file
            filepath = save_to_json(data, city_id)
            
            if filepath:
                results.append({
                    "city_id": city_id,
                    "city_name": city_data["name"],
                    "filepath": str(filepath),
                    "success": True
                })
                
                # Generate summary
                summary = generate_summary(data)
                summaries.append(summary)
        else:
            results.append({
                "city_id": city_id,
                "city_name": city_data["name"],
                "success": False
            })
        
        # Be nice to the API (though it's unlimited)
        time.sleep(1)
    
    # Print final summary
    print("\n" + "=" * 70)
    print(" FETCH SUMMARY")
    print("=" * 70)
    
    successful = sum(1 for r in results if r["success"])
    print(f"\n Successfully fetched: {successful}/{len(CITIES)} cities")
    
    for summary in summaries:
        print(f"\n📍 {summary.get('city', 'Unknown')}")
        print(f"   Records: {summary.get('total_records', 0):,}")
        
        if "temperature" in summary:
            temp = summary["temperature"]
            print(f"   Temperature: {temp['min']:.1f}°C to {temp['max']:.1f}°C (avg: {temp['avg']:.1f}°C)")
        
        if "precipitation" in summary:
            precip = summary["precipitation"]
            print(f"   Precipitation: {precip['total_mm']:.1f}mm total, {precip['total_hours_with_rain']} hours with rain")
    
    # Save summary to file
    summary_file = OUTPUT_DIR / "fetch_summary.json"
    with open(summary_file, 'w') as f:
        json.dump({
            "fetch_date": datetime.now().isoformat(),
            "date_range": {"start": START_DATE, "end": END_DATE},
            "results": results,
            "summaries": summaries
        }, f, indent=2)
    
    print(f"\n Summary saved to: {summary_file}")
    print("\n Data fetch complete!")
    print("\n Next steps:")
    print("   1. Run: python scripts/load_historical_to_mongo.py")
    print("   2. Then: python scripts/create_weather_patterns.py")
    print("   3. Finally: python scripts/load_to_chroma.py")


if __name__ == "__main__":
    main()

