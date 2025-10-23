"""
Tool for fetching current weather and forecast data.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import requests
import logging
from langchain.tools import tool

# Set up logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


# City coordinates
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


def get_season(month: int) -> str:
    """Determine season from month (Northern Hemisphere)."""
    if month in [3, 4, 5]:
        return "spring"
    elif month in [6, 7, 8]:
        return "summer"
    elif month in [9, 10, 11]:
        return "fall"
    else:
        return "winter"


def get_weather_condition(wmo_code: int) -> str:
    """Convert WMO weather code to condition string."""
    if wmo_code == 0 or wmo_code == 1:
        return "clear"
    elif wmo_code in [2, 3]:
        return "cloudy"
    elif wmo_code in [45, 48]:
        return "foggy"
    elif wmo_code in [51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82]:
        return "rainy"
    elif wmo_code in [71, 73, 75, 77, 85, 86]:
        return "snowy"
    elif wmo_code in [95, 96, 99]:
        return "stormy"
    else:
        return "clear"


@tool
def get_current_weather(location: str) -> Dict[str, Any]:
    """
    Fetch current weather conditions and forecast for a location.
    
    This tool retrieves:
    - Current weather conditions (temperature, pressure, humidity, wind, etc.)
    - 7-day forecast
    - Recent 4-day trend (for pattern matching)
    
    Args:
        location: City name (e.g., "new_york" or "los_angeles")
    
    Returns:
        Dictionary containing current weather, forecast, and recent trend data
    
    Example:
        >>> result = get_current_weather("new_york")
        >>> print(result["current"]["temperature"])
        18.5
    """
    logger.info(f"get_current_weather called:")
    logger.info(f"   Location: {location}")
    
    # Normalize location (handle "Los Angeles, CA" or "los_angeles" formats)
    location_key = location.lower().split(',')[0].strip().replace(" ", "_")
    
    if location_key not in CITIES:
        return {
            "error": f"Unknown location: {location}. Available: {', '.join(CITIES.keys())}",
            "available_cities": list(CITIES.keys())
        }
    
    city = CITIES[location_key]
    
    try:
        logger.info(f"   Fetching weather from Open-Meteo API...")
        # Build API request for current + forecast
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "current": [
                "temperature_2m",
                "relative_humidity_2m", 
                "pressure_msl",
                "wind_speed_10m",
                "wind_direction_10m",
                "weather_code",
                "precipitation"
            ],
            "hourly": [
                "temperature_2m",
                "relative_humidity_2m",
                "pressure_msl",
                "wind_speed_10m",
                "wind_direction_10m",
                "weather_code",
                "precipitation"
            ],
            "forecast_days": 7,
            "timezone": city.get("timezone", "auto")  # Use city's timezone
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Parse current conditions
        current = data.get("current", {})
        current_time = datetime.fromisoformat(current["time"])
        
        current_weather = {
            "timestamp": current["time"],
            "temperature": current["temperature_2m"],
            "humidity": current["relative_humidity_2m"],
            "pressure": current["pressure_msl"],
            "wind_speed": current["wind_speed_10m"] / 3.6,  # Convert km/h to m/s
            "wind_direction": current["wind_direction_10m"],
            "condition": get_weather_condition(current["weather_code"]),
            "precipitation": current.get("precipitation", 0.0),
            "season": get_season(current_time.month)
        }
        
        # Parse hourly forecast (next 7 days)
        hourly = data.get("hourly", {})
        forecast_hours = []
        
        for i in range(min(168, len(hourly["time"]))):  # 168 hours = 7 days
            forecast_hours.append({
                "timestamp": hourly["time"][i],
                "hours_ahead": i + 1,
                "temperature": hourly["temperature_2m"][i],
                "humidity": hourly["relative_humidity_2m"][i],
                "pressure": hourly["pressure_msl"][i],
                "wind_speed": hourly["wind_speed_10m"][i] / 3.6,
                "wind_direction": hourly["wind_direction_10m"][i],
                "condition": get_weather_condition(hourly["weather_code"][i]),
                "precipitation": hourly["precipitation"][i]
            })
        
        # Get last 96 hours (4 days) for pattern matching
        # Note: Open-Meteo forecast API doesn't provide historical data
        # For now, we'll use the forecast data to show recent trend
        recent_trend = forecast_hours[:96] if len(forecast_hours) >= 96 else forecast_hours
        
        # Calculate trend information for the last 4 days
        if len(recent_trend) >= 4:
            temps = [h["temperature"] for h in recent_trend[:96]]
            pressures = [h["pressure"] for h in recent_trend[:96]]
            
            temp_change = temps[-1] - temps[0] if len(temps) > 0 else 0
            pressure_change = pressures[-1] - pressures[0] if len(pressures) > 0 else 0
            
            # Determine trends
            temp_trend = "rising" if temp_change > 1 else "falling" if temp_change < -1 else "stable"
            pressure_trend = "rising" if pressure_change > 1 else "falling" if pressure_change < -1 else "stable"
        else:
            temp_trend = "stable"
            pressure_trend = "stable"
        
        # Create daily forecast summary (next 7 days)
        daily_forecast = []
        for day in range(7):
            day_start = day * 24
            day_end = (day + 1) * 24
            day_hours = forecast_hours[day_start:day_end]
            
            if day_hours:
                daily_forecast.append({
                    "day": day + 1,
                    "date": day_hours[0]["timestamp"].split("T")[0],
                    "temp_min": min(h["temperature"] for h in day_hours),
                    "temp_max": max(h["temperature"] for h in day_hours),
                    "temp_avg": sum(h["temperature"] for h in day_hours) / len(day_hours),
                    "dominant_condition": max(set(h["condition"] for h in day_hours), 
                                             key=[h["condition"] for h in day_hours].count),
                    "precipitation_total": sum(h["precipitation"] for h in day_hours)
                })
        
        logger.info(f"   Weather data retrieved successfully")
        logger.info(f"   Current: {current_weather['temperature']}°C, {current_weather['condition']}")
        logger.info(f"   Daily forecast: {len(daily_forecast)} days")
        logger.info(f"   Returning weather data")
        
        return {
            "location": city["name"],
            "station_id": city["station_id"],
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "current": current_weather,
            "forecast_hourly": forecast_hours[:168],  # 7 days hourly
            "forecast_daily": daily_forecast,
            "recent_trend": {
                "temp_trend": temp_trend,
                "pressure_trend": pressure_trend
            },
            "fetched_at": datetime.now().isoformat()
        }
        
    except requests.exceptions.RequestException as e:
        logger.error(f"   Request error: {str(e)}")
        return {
            "error": f"Failed to fetch weather data: {str(e)}",
            "location": city["name"]
        }
    except Exception as e:
        logger.error(f"   Unexpected error: {str(e)}")
        return {
            "error": f"Unexpected error: {str(e)}",
            "location": city["name"]
        }


@tool
def get_week_forecast(location: str) -> Dict[str, Any]:
    """
    Get a detailed 7-day weather forecast with daily summaries for accuracy analysis.
    
    Use this tool when you need specific forecast data to compare against historical patterns.
    Returns daily temperature ranges, conditions, and precipitation for the next week.
    
    Args:
        location: City name (e.g., "new_york" or "los_angeles")
    
    Returns:
        Dictionary with 7-day forecast, daily highs/lows, conditions, and summary statistics
    
    Example:
        >>> forecast = get_week_forecast("new_york")
        >>> print(forecast['daily_forecast'][0])  # Tomorrow's forecast
    """
    logger.info(f"📅 get_week_forecast called:")
    logger.info(f"   Location: {location}")
    
    # Normalize location (handle "Los Angeles, CA" or "los_angeles" formats)
    location_key = location.lower().split(',')[0].strip().replace(" ", "_")
    
    if location_key not in CITIES:
        logger.warning(f"   Unknown location: {location}")
        return {
            "error": f"Unknown location: {location}. Available: {', '.join(CITIES.keys())}",
            "available_cities": list(CITIES.keys())
        }
    
    city = CITIES[location_key]
    
    try:
        logger.info(f"   Fetching 7-day forecast and current weather from Open-Meteo API...")
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "current": ["temperature_2m", "relative_humidity_2m", "weather_code", 
                       "surface_pressure", "wind_speed_10m"],
            "daily": [
                "temperature_2m_max",
                "temperature_2m_min",
                "weather_code",
                "precipitation_sum",
                "wind_speed_10m_max",
                "wind_direction_10m_dominant"
            ],
            "forecast_days": 7,
            "timezone": city.get("timezone", "auto")  # Use city's timezone
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # Extract current weather for display
        current = data.get("current", {})
        current_weather_display = {
            "location": city["name"],
            "current": {
                "temperature": current.get("temperature_2m", 0),
                "condition": get_weather_condition(current.get("weather_code", 0)),
                "humidity": current.get("relative_humidity_2m", 0),
                "wind_speed": current.get("wind_speed_10m", 0),
                "pressure": current.get("surface_pressure", 0)
            }
        }
        
        logger.info(f"   Current: {current_weather_display['current']['temperature']}°C, {current_weather_display['current']['condition']}")
        
        daily = data.get("daily", {})
        daily_forecast = []
        
        for i in range(len(daily["time"])):
            # Create day label (Today, Tomorrow, or the date)
            if i == 0:
                day_label = "Today"
            elif i == 1:
                day_label = "Tomorrow"
            else:
                day_label = f"Day {i + 1}"
            
            day_data = {
                "day": i + 1,
                "day_label": day_label,  # Explicit label: "Today", "Tomorrow", etc.
                "date": daily["time"][i],
                "temp_max": daily["temperature_2m_max"][i],
                "temp_min": daily["temperature_2m_min"][i],
                "temp_avg": (daily["temperature_2m_max"][i] + daily["temperature_2m_min"][i]) / 2,
                "dominant_condition": get_weather_condition(daily["weather_code"][i]),
                "precipitation_total": daily["precipitation_sum"][i],
                "wind_speed_max": daily["wind_speed_10m_max"][i] / 3.6,  # km/h to m/s
                "wind_direction": daily["wind_direction_10m_dominant"][i]
            }
            daily_forecast.append(day_data)
        
        logger.info(f"   7-day forecast retrieved: {len(daily_forecast)} days")
        if daily_forecast:
            logger.info(f"   Today: {daily_forecast[0]['temp_max']}°C (high), {daily_forecast[0]['dominant_condition']}")
            if len(daily_forecast) > 1:
                logger.info(f"   Tomorrow: {daily_forecast[1]['temp_max']}°C (high), {daily_forecast[1]['dominant_condition']}")
        logger.info(f"   Returning forecast data with current weather")
        
        return {
            "location": city["name"],
            "station_id": city["station_id"],
            "forecast_start": daily["time"][0],
            "forecast_end": daily["time"][-1],
            "daily_forecast": daily_forecast,
            "summary": {
                "avg_high": sum(d["temp_max"] for d in daily_forecast) / len(daily_forecast),
                "avg_low": sum(d["temp_min"] for d in daily_forecast) / len(daily_forecast),
                "total_precipitation": sum(d["precipitation_total"] for d in daily_forecast),
                "conditions": [d["dominant_condition"] for d in daily_forecast]
            },
            # Add current weather for frontend display (agent doesn't see this, only frontend uses it)
            "current_weather_display": current_weather_display
        }
        
    except Exception as e:
        logger.error(f"   Error in get_week_forecast: {str(e)}")
        logger.error(f"   Exception type: {type(e).__name__}")
        import traceback
        logger.error(f"   Traceback: {traceback.format_exc()}")
        return {
            "error": f"Failed to get forecast: {str(e)}",
            "location": location
        }

