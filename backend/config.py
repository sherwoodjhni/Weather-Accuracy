"""
Application configuration.
"""

import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # API Keys
    openai_api_key: str = Field(..., description="OpenAI API key")
    
    # Database
    mongodb_url: str = Field(default="mongodb://localhost:27017", description="MongoDB connection URL")
    database_name: str = Field(default="weather_prediction", description="Database name")
    
    # Weather APIs
    openweather_api_key: Optional[str] = Field(None, description="OpenWeatherMap API key")
    accuweather_api_key: Optional[str] = Field(None, description="AccuWeather API key")
    noaa_api_key: Optional[str] = Field(None, description="NOAA API key")
    
    # Chroma Vector Store
    chroma_api_key: str = Field(..., description="Chroma Cloud API key")
    chroma_tenant: str = Field(..., description="Chroma Cloud tenant ID")
    chroma_database: str = Field(default="Dev", description="Chroma Cloud database name")
    chroma_persist_directory: str = Field(default="./chroma_db", description="Chroma persistence directory")
    
    # Application
    app_name: str = Field(default="Weather Prediction Agent", description="Application name")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Log level")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    cors_origins: list[str] = Field(default=["http://localhost:3000"], description="CORS origins")
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=60, description="Rate limit per minute")
    
    # Weather Data Configuration
    max_historical_days: int = Field(default=365, description="Maximum historical days to fetch")
    forecast_hours_ahead: int = Field(default=72, description="Hours ahead for forecasts")
    data_refresh_interval_hours: int = Field(default=6, description="Data refresh interval in hours")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
