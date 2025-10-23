"""
MongoDB database configuration and models.
"""

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class WeatherCondition(str, Enum):
    """Weather condition types."""
    CLEAR = "clear"
    CLOUDY = "cloudy"
    RAINY = "rainy"
    SNOWY = "snowy"
    STORMY = "stormy"
    FOGGY = "foggy"


class ForecastSource(str, Enum):
    """Weather forecast data sources."""
    OPENWEATHER = "openweather"
    ACCUWEATHER = "accuweather"
    NOAA = "noaa"
    WEATHER_UNDERGROUND = "weather_underground"


class WeatherStation(BaseModel):
    """Weather station metadata."""
    id: str = Field(..., description="Station ID")
    name: str = Field(..., description="Station name")
    location: str = Field(..., description="Location name")
    latitude: float = Field(..., description="Latitude")
    longitude: float = Field(..., description="Longitude")
    elevation: Optional[float] = Field(None, description="Elevation in meters")
    country: str = Field(..., description="Country code")
    state: Optional[str] = Field(None, description="State/Province")
    timezone: str = Field(..., description="Timezone")
    is_active: bool = Field(True, description="Whether station is active")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class HistoricalWeather(BaseModel):
    """Historical weather data document."""
    station_id: str = Field(..., description="Weather station ID")
    timestamp: datetime = Field(..., description="Data timestamp")
    temperature: float = Field(..., description="Temperature in Celsius")
    humidity: float = Field(..., ge=0, le=100, description="Humidity percentage")
    pressure: float = Field(..., description="Atmospheric pressure in hPa")
    wind_speed: float = Field(..., ge=0, description="Wind speed in m/s")
    wind_direction: float = Field(..., ge=0, le=360, description="Wind direction in degrees")
    condition: WeatherCondition = Field(..., description="Weather condition")
    precipitation: Optional[float] = Field(None, ge=0, description="Precipitation in mm")
    visibility: Optional[float] = Field(None, ge=0, description="Visibility in km")
    uv_index: Optional[float] = Field(None, ge=0, le=11, description="UV index")
    source: ForecastSource = Field(..., description="Data source")
    accuracy_score: Optional[float] = Field(None, ge=0, le=1, description="Historical accuracy score")
    created_at: datetime = Field(default_factory=datetime.now)


class WeatherForecast(BaseModel):
    """Weather forecast document."""
    station_id: str = Field(..., description="Weather station ID")
    forecast_timestamp: datetime = Field(..., description="When forecast was made")
    target_timestamp: datetime = Field(..., description="When forecast is for")
    hours_ahead: int = Field(..., ge=0, description="Hours ahead this forecast is for")
    temperature: float = Field(..., description="Temperature in Celsius")
    humidity: float = Field(..., ge=0, le=100, description="Humidity percentage")
    pressure: float = Field(..., description="Atmospheric pressure in hPa")
    wind_speed: float = Field(..., ge=0, description="Wind speed in m/s")
    wind_direction: float = Field(..., ge=0, le=360, description="Wind direction in degrees")
    condition: WeatherCondition = Field(..., description="Weather condition")
    precipitation: Optional[float] = Field(None, ge=0, description="Precipitation in mm")
    visibility: Optional[float] = Field(None, ge=0, description="Visibility in km")
    uv_index: Optional[float] = Field(None, ge=0, le=11, description="UV index")
    source: ForecastSource = Field(..., description="Forecast source")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Forecast confidence")
    created_at: datetime = Field(default_factory=datetime.now)


class AccuracyMetrics(BaseModel):
    """Forecast accuracy tracking document."""
    station_id: str = Field(..., description="Weather station ID")
    forecast_id: str = Field(..., description="Forecast ID")
    source: ForecastSource = Field(..., description="Forecast source")
    forecast_timestamp: datetime = Field(..., description="When forecast was made")
    target_timestamp: datetime = Field(..., description="When forecast was for")
    actual_timestamp: datetime = Field(..., description="When actual data was recorded")
    hours_ahead: int = Field(..., ge=0, description="Hours ahead forecast was for")
    
    # Accuracy scores (0-1, where 1 is perfect)
    temperature_accuracy: float = Field(..., ge=0, le=1, description="Temperature accuracy")
    humidity_accuracy: float = Field(..., ge=0, le=1, description="Humidity accuracy")
    pressure_accuracy: float = Field(..., ge=0, le=1, description="Pressure accuracy")
    wind_accuracy: float = Field(..., ge=0, le=1, description="Wind accuracy")
    condition_accuracy: float = Field(..., ge=0, le=1, description="Condition accuracy")
    overall_accuracy: float = Field(..., ge=0, le=1, description="Overall accuracy")
    
    # Error metrics
    temperature_error: float = Field(..., description="Temperature error in Celsius")
    humidity_error: float = Field(..., description="Humidity error percentage")
    pressure_error: float = Field(..., description="Pressure error in hPa")
    wind_speed_error: float = Field(..., description="Wind speed error in m/s")
    
    created_at: datetime = Field(default_factory=datetime.now)


class WeatherPattern(BaseModel):
    """Weather pattern for similarity matching."""
    pattern_id: str = Field(..., description="Unique pattern identifier")
    station_id: str = Field(..., description="Weather station ID")
    pattern_name: str = Field(..., description="Human-readable pattern name")
    season: str = Field(..., description="Season (spring, summer, fall, winter)")
    start_timestamp: datetime = Field(..., description="Pattern start time")
    end_timestamp: datetime = Field(..., description="Pattern end time")
    duration_hours: int = Field(..., ge=1, description="Pattern duration in hours")
    
    # Weather conditions sequence
    conditions: List[Dict[str, Any]] = Field(..., description="Sequence of weather conditions")
    
    # Pattern characteristics
    avg_temperature: float = Field(..., description="Average temperature")
    temperature_variance: float = Field(..., description="Temperature variance")
    precipitation_probability: float = Field(..., ge=0, le=1, description="Precipitation probability")
    wind_intensity: float = Field(..., ge=0, description="Average wind intensity")
    
    # Accuracy and reliability
    historical_accuracy: float = Field(..., ge=0, le=1, description="Historical accuracy")
    pattern_frequency: int = Field(..., ge=0, description="How often this pattern occurs")
    confidence_score: float = Field(..., ge=0, le=1, description="Pattern confidence")
    
    # Vector embedding for similarity search
    embedding: Optional[List[float]] = Field(None, description="Vector embedding")
    
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class UserInteraction(BaseModel):
    """User interaction tracking."""
    user_id: Optional[str] = Field(None, description="User identifier")
    session_id: str = Field(..., description="Session identifier")
    location: str = Field(..., description="Location queried")
    query_type: str = Field(..., description="Type of query (forecast, accuracy, etc.)")
    query_timestamp: datetime = Field(..., description="When query was made")
    response_time_ms: Optional[int] = Field(None, description="Response time in milliseconds")
    accuracy_estimate: Optional[float] = Field(None, ge=0, le=1, description="Accuracy estimate provided")
    user_satisfaction: Optional[int] = Field(None, ge=1, le=5, description="User satisfaction rating")
    feedback: Optional[str] = Field(None, description="User feedback")
    created_at: datetime = Field(default_factory=datetime.now)


class DatabaseConfig:
    """Database configuration and connection management."""
    
    def __init__(self, mongodb_url: str, database_name: str):
        self.mongodb_url = mongodb_url
        self.database_name = database_name
        self.client: Optional[AsyncIOMotorClient] = None
    
    async def connect(self):
        """Connect to MongoDB."""
        self.client = AsyncIOMotorClient(self.mongodb_url)
        
        # Initialize Beanie with all document models
        await init_beanie(
            database=self.client[self.database_name],
            document_models=[
                WeatherStation,
                HistoricalWeather,
                WeatherForecast,
                AccuracyMetrics,
                WeatherPattern,
                UserInteraction
            ]
        )
    
    async def disconnect(self):
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
    
    async def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        if not self.client:
            return {"error": "Not connected"}
        
        db = self.client[self.database_name]
        stats = await db.command("dbStats")
        
        # Get collection counts
        collections = {
            "weather_stations": await WeatherStation.count(),
            "historical_weather": await HistoricalWeather.count(),
            "forecasts": await WeatherForecast.count(),
            "accuracy_metrics": await AccuracyMetrics.count(),
            "weather_patterns": await WeatherPattern.count(),
            "user_interactions": await UserInteraction.count()
        }
        
        return {
            "database_name": self.database_name,
            "collections": collections,
            "storage_size": stats.get("storageSize", 0),
            "data_size": stats.get("dataSize", 0),
            "index_size": stats.get("indexSize", 0)
        }
