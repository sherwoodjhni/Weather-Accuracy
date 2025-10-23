#!/usr/bin/env python3
"""
Database initialization script for the weather prediction system.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from models.database import DatabaseConfig, WeatherStation
from config import settings


async def init_database():
    """Initialize the database with sample data."""
    
    print("  Initializing Weather Prediction Database...")
    
    # Connect to database
    db_config = DatabaseConfig(
        mongodb_url=settings.mongodb_url,
        database_name=settings.database_name
    )
    
    try:
        await db_config.connect()
        print(" Connected to MongoDB")
        
        # Create sample weather stations
        sample_stations = [
            WeatherStation(
                id="NYC001",
                name="Central Park Weather Station",
                location="New York, NY",
                latitude=40.7829,
                longitude=-73.9654,
                elevation=10,
                country="US",
                state="NY",
                timezone="America/New_York"
            ),
            WeatherStation(
                id="LAX001",
                name="Los Angeles International Airport",
                location="Los Angeles, CA",
                latitude=33.9425,
                longitude=-118.4081,
                elevation=38,
                country="US",
                state="CA",
                timezone="America/Los_Angeles"
            ),
            WeatherStation(
                id="CHI001",
                name="Chicago O'Hare International Airport",
                location="Chicago, IL",
                latitude=41.9786,
                longitude=-87.9048,
                elevation=201,
                country="US",
                state="IL",
                timezone="America/Chicago"
            ),
            WeatherStation(
                id="MIA001",
                name="Miami International Airport",
                location="Miami, FL",
                latitude=25.7959,
                longitude=-80.2870,
                elevation=2,
                country="US",
                state="FL",
                timezone="America/New_York"
            ),
            WeatherStation(
                id="SEA001",
                name="Seattle-Tacoma International Airport",
                location="Seattle, WA",
                latitude=47.4502,
                longitude=-122.3088,
                elevation=132,
                country="US",
                state="WA",
                timezone="America/Los_Angeles"
            )
        ]
        
        # Insert sample stations
        for station in sample_stations:
            existing = await WeatherStation.find_one(WeatherStation.id == station.id)
            if not existing:
                await station.insert()
                print(f" Created station: {station.name}")
            else:
                print(f"ℹ  Station already exists: {station.name}")
        
        # Get database stats
        stats = await db_config.get_database_stats()
        print("\n Database Statistics:")
        for collection, count in stats["collections"].items():
            print(f"  {collection}: {count} documents")
        
        print(f"\n Storage Size: {stats['storage_size']} bytes")
        print(f"📈 Data Size: {stats['data_size']} bytes")
        
        print("\n Database initialization complete!")
        
    except Exception as e:
        print(f" Error initializing database: {e}")
        return False
    
    finally:
        await db_config.disconnect()
        print("🔌 Disconnected from MongoDB")
    
    return True


async def main():
    """Main function."""
    print("Weather Prediction Agent - Database Initialization")
    print("=" * 50)
    
    success = await init_database()
    
    if success:
        print("\n Database setup complete! You can now start the application.")
        print("\nNext steps:")
        print("1. Set up your API keys in the .env file")
        print("2. Run: python -m uvicorn api.main:app --reload")
        print("3. Visit: http://localhost:8000/docs")
    else:
        print("\n Database setup failed. Please check your MongoDB connection.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
