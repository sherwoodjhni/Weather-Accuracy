#!/usr/bin/env python3
"""
Load historical weather data from JSON files to MongoDB.

This script:
1. Reads historical weather JSON files from data/historical_weather/
2. Transforms Open-Meteo format to our database schema
3. Inserts records into MongoDB
4. Creates appropriate indexes
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from pymongo import MongoClient, ASCENDING, UpdateOne
from pymongo.errors import BulkWriteError

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Load environment variables if .env exists
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / "env.master")

# Get MongoDB configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")


# WMO Weather code mapping to our WeatherCondition enum
# Reference: https://open-meteo.com/en/docs
WMO_CODE_MAP = {
    0: "clear",           # Clear sky
    1: "clear",           # Mainly clear
    2: "cloudy",          # Partly cloudy
    3: "cloudy",          # Overcast
    45: "foggy",          # Fog
    48: "foggy",          # Depositing rime fog
    51: "rainy",          # Drizzle: Light
    53: "rainy",          # Drizzle: Moderate
    55: "rainy",          # Drizzle: Dense
    56: "rainy",          # Freezing Drizzle: Light
    57: "rainy",          # Freezing Drizzle: Dense
    61: "rainy",          # Rain: Slight
    63: "rainy",          # Rain: Moderate
    65: "rainy",          # Rain: Heavy
    66: "rainy",          # Freezing Rain: Light
    67: "rainy",          # Freezing Rain: Heavy
    71: "snowy",          # Snow fall: Slight
    73: "snowy",          # Snow fall: Moderate
    75: "snowy",          # Snow fall: Heavy
    77: "snowy",          # Snow grains
    80: "rainy",          # Rain showers: Slight
    81: "rainy",          # Rain showers: Moderate
    82: "rainy",          # Rain showers: Violent
    85: "snowy",          # Snow showers: Slight
    86: "snowy",          # Snow showers: Heavy
    95: "stormy",         # Thunderstorm: Slight or moderate
    96: "stormy",         # Thunderstorm with slight hail
    99: "stormy",         # Thunderstorm with heavy hail
}


def get_weather_condition(wmo_code: int) -> str:
    """Convert WMO weather code to our weather condition."""
    return WMO_CODE_MAP.get(wmo_code, "clear")


def get_season(timestamp: datetime) -> str:
    """Determine season from timestamp (Northern Hemisphere)."""
    month = timestamp.month
    if month in [3, 4, 5]:
        return "spring"
    elif month in [6, 7, 8]:
        return "summer"
    elif month in [9, 10, 11]:
        return "fall"
    else:
        return "winter"


def parse_historical_file(filepath: Path) -> Dict:
    """Parse a historical weather JSON file."""
    print(f"📖 Reading {filepath.name}...")
    with open(filepath, 'r') as f:
        return json.load(f)


def transform_to_documents(
    data: Dict,
    station_id: str,
    location_name: str
) -> List[Dict]:
    """
    Transform Open-Meteo format to our database document format.
    
    Args:
        data: Raw data from Open-Meteo
        station_id: Unique station identifier
        location_name: Human-readable location name
    
    Returns:
        List of document dictionaries ready for MongoDB
    """
    documents = []
    hourly = data['hourly']
    
    # Get the arrays
    times = hourly['time']
    temperatures = hourly['temperature_2m']
    humidities = hourly['relative_humidity_2m']
    pressures = hourly['pressure_msl']
    wind_speeds = hourly['wind_speed_10m']
    wind_directions = hourly['wind_direction_10m']
    precipitations = hourly['precipitation']
    weather_codes = hourly['weather_code']
    cloud_covers = hourly.get('cloud_cover', [None] * len(times))
    
    # Process each hourly record
    for i, timestamp_str in enumerate(times):
        # Parse timestamp
        timestamp = datetime.fromisoformat(timestamp_str)
        
        # Skip if we have None values for critical fields
        if (temperatures[i] is None or 
            humidities[i] is None or 
            pressures[i] is None):
            continue
        
        # Convert wind speed from km/h to m/s
        wind_speed_ms = wind_speeds[i] / 3.6 if wind_speeds[i] is not None else 0.0
        
        # Create document
        doc = {
            "station_id": station_id,
            "location_name": location_name,
            "timestamp": timestamp,
            "temperature": float(temperatures[i]),
            "humidity": float(humidities[i]),
            "pressure": float(pressures[i]),
            "wind_speed": float(wind_speed_ms),
            "wind_direction": float(wind_directions[i]) if wind_directions[i] is not None else 0.0,
            "condition": get_weather_condition(weather_codes[i] if weather_codes[i] is not None else 0),
            "precipitation": float(precipitations[i]) if precipitations[i] is not None else 0.0,
            "cloud_cover": float(cloud_covers[i]) if cloud_covers[i] is not None else 0.0,
            "season": get_season(timestamp),
            "source": "open_meteo",
            "created_at": datetime.now(),
            # Location metadata
            "latitude": data['latitude'],
            "longitude": data['longitude'],
            "elevation": data.get('elevation', 0.0),
            "timezone": data.get('timezone', 'UTC')
        }
        
        documents.append(doc)
    
    return documents


def create_indexes(collection):
    """Create indexes for efficient querying."""
    print(" Creating indexes...")
    
    # Compound index for station + timestamp (most common query)
    collection.create_index([
        ("station_id", ASCENDING),
        ("timestamp", ASCENDING)
    ], unique=True, name="station_timestamp_idx")
    
    # Index for timestamp queries
    collection.create_index([("timestamp", ASCENDING)], name="timestamp_idx")
    
    # Index for location queries
    collection.create_index([("station_id", ASCENDING)], name="station_idx")
    
    # Index for seasonal queries
    collection.create_index([
        ("season", ASCENDING),
        ("station_id", ASCENDING)
    ], name="season_station_idx")
    
    print(" Indexes created")


def load_to_mongodb(documents: List[Dict], collection, batch_size: int = 1000):
    """
    Load documents to MongoDB using bulk upsert operations.
    
    Args:
        documents: List of documents to insert
        collection: MongoDB collection
        batch_size: Number of documents per batch
    """
    total = len(documents)
    print(f" Loading {total:,} records to MongoDB...")
    
    # Process in batches
    for i in range(0, total, batch_size):
        batch = documents[i:i + batch_size]
        
        # Create upsert operations
        operations = [
            UpdateOne(
                {"station_id": doc["station_id"], "timestamp": doc["timestamp"]},
                {"$set": doc},
                upsert=True
            )
            for doc in batch
        ]
        
        try:
            result = collection.bulk_write(operations, ordered=False)
            inserted = result.upserted_count
            modified = result.modified_count
            
            if inserted > 0 or modified > 0:
                print(f"  ✓ Batch {i//batch_size + 1}: "
                      f"{inserted} inserted, {modified} updated")
        
        except BulkWriteError as e:
            # Some documents may have been inserted despite errors
            print(f"    Batch {i//batch_size + 1}: {len(e.details.get('writeErrors', []))} errors")
            # Continue with next batch


def main():
    """Main execution."""
    print("=" * 60)
    print("🌦  Historical Weather Data → MongoDB")
    print("=" * 60)
    
    # Connect to MongoDB
    print(f"\n🔌 Connecting to MongoDB at {MONGODB_URL}...")
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    collection = db['historical_weather']
    
    # Check connection
    try:
        client.admin.command('ping')
        print(" MongoDB connected")
    except Exception as e:
        print(f" MongoDB connection failed: {e}")
        sys.exit(1)
    
    # Get data directory
    data_dir = Path(__file__).parent.parent / "data" / "historical_weather"
    
    # City mapping
    cities = {
        "new_york": {
            "station_id": "NYC_001",
            "location_name": "New York, NY",
            "filename": "new_york_2015-01-01_to_2024-12-31.json"
        },
        "los_angeles": {
            "station_id": "LAX_001",
            "location_name": "Los Angeles, CA",
            "filename": "los_angeles_2015-01-01_to_2024-12-31.json"
        }
    }
    
    total_documents = 0
    
    # Process each city
    for city_id, city_info in cities.items():
        print(f"\n{'='*60}")
        print(f"📍 Processing: {city_info['location_name']}")
        print('='*60)
        
        filepath = data_dir / city_info['filename']
        
        if not filepath.exists():
            print(f"  File not found: {filepath}")
            continue
        
        # Parse the file
        data = parse_historical_file(filepath)
        
        # Transform to documents
        print(" Transforming data...")
        documents = transform_to_documents(
            data,
            city_info['station_id'],
            city_info['location_name']
        )
        
        print(f" Transformed {len(documents):,} records")
        
        # Load to MongoDB
        load_to_mongodb(documents, collection)
        
        total_documents += len(documents)
    
    # Create indexes
    print(f"\n{'='*60}")
    create_indexes(collection)
    
    # Show summary
    print(f"\n{'='*60}")
    print(" Summary")
    print('='*60)
    count = collection.count_documents({})
    print(f"Total documents in database: {count:,}")
    print(f"Documents processed: {total_documents:,}")
    
    # Show sample statistics
    print("\n📈 Database Statistics:")
    for city_id, city_info in cities.items():
        station_count = collection.count_documents({"station_id": city_info['station_id']})
        print(f"  {city_info['location_name']}: {station_count:,} records")
    
    # Show date range
    print("\n📅 Date Range:")
    oldest = collection.find_one(sort=[("timestamp", ASCENDING)])
    newest = collection.find_one(sort=[("timestamp", -1)])
    if oldest and newest:
        print(f"  From: {oldest['timestamp']}")
        print(f"  To:   {newest['timestamp']}")
    
    print("\n Data loading complete!")
    print("="*60)
    
    client.close()


if __name__ == "__main__":
    main()

