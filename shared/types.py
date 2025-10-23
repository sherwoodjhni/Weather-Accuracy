"""
Shared type definitions for the weather prediction system.
"""

from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from pydantic import BaseModel, Field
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


class WeatherData(BaseModel):
    """Base weather data structure."""
    temperature: float = Field(..., description="Temperature in Celsius")
    humidity: float = Field(..., ge=0, le=100, description="Humidity percentage")
    pressure: float = Field(..., description="Atmospheric pressure in hPa")
    wind_speed: float = Field(..., ge=0, description="Wind speed in m/s")
    wind_direction: float = Field(..., ge=0, le=360, description="Wind direction in degrees")
    condition: WeatherCondition = Field(..., description="Weather condition")
    timestamp: datetime = Field(..., description="Data timestamp")
    location: str = Field(..., description="Location identifier")


class HistoricalWeatherData(WeatherData):
    """Historical weather data with additional metadata."""
    source: ForecastSource = Field(..., description="Data source")
    accuracy_score: Optional[float] = Field(None, ge=0, le=1, description="Historical accuracy score")


class ForecastData(WeatherData):
    """Weather forecast data."""
    source: ForecastSource = Field(..., description="Forecast source")
    forecast_hours_ahead: int = Field(..., ge=0, description="Hours ahead this forecast is for")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Forecast confidence score")


class AccuracyEstimate(BaseModel):
    """Weather forecast accuracy estimate."""
    overall_accuracy: float = Field(..., ge=0, le=1, description="Overall accuracy score")
    temperature_accuracy: float = Field(..., ge=0, le=1, description="Temperature prediction accuracy")
    precipitation_accuracy: float = Field(..., ge=0, le=1, description="Precipitation prediction accuracy")
    wind_accuracy: float = Field(..., ge=0, le=1, description="Wind prediction accuracy")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in accuracy estimate")
    historical_matches: int = Field(..., ge=0, description="Number of similar historical patterns found")
    source_reliability: Dict[ForecastSource, float] = Field(..., description="Source reliability scores")


class WeatherPattern(BaseModel):
    """Weather pattern for similarity matching."""
    pattern_id: str = Field(..., description="Unique pattern identifier")
    conditions: List[WeatherData] = Field(..., description="Sequence of weather conditions")
    season: str = Field(..., description="Season (spring, summer, fall, winter)")
    location: str = Field(..., description="Location where pattern occurred")
    accuracy_outcome: float = Field(..., ge=0, le=1, description="Actual accuracy of forecasts during this pattern")
    embedding: Optional[List[float]] = Field(None, description="Vector embedding for similarity search")


class AgentRequest(BaseModel):
    """Request to the weather prediction agent."""
    location: str = Field(..., description="Location for weather prediction")
    date_range: Optional[tuple[datetime, datetime]] = Field(None, description="Date range for analysis")
    include_historical: bool = Field(True, description="Include historical analysis")
    sources: List[ForecastSource] = Field(default_factory=list, description="Specific forecast sources to use")


class AgentResponse(BaseModel):
    """Response from the weather prediction agent."""
    location: str = Field(..., description="Location analyzed")
    current_forecasts: List[ForecastData] = Field(..., description="Current weather forecasts")
    accuracy_estimate: AccuracyEstimate = Field(..., description="Accuracy estimate for forecasts")
    historical_insights: List[str] = Field(..., description="Insights from historical analysis")
    similar_patterns: List[WeatherPattern] = Field(..., description="Similar historical weather patterns")
    recommendations: List[str] = Field(..., description="Recommendations based on analysis")
    timestamp: datetime = Field(default_factory=datetime.now, description="Response timestamp")
