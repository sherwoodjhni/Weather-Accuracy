#!/usr/bin/env python3
"""
Create 4-day weather patterns from historical data.

This script:
1. Reads historical weather data from MongoDB
2. Creates sliding 4-day windows (96 hours)
3. Calculates pattern features and statistics
4. Stores patterns in MongoDB for later embedding generation

Pattern Structure:
- 4 consecutive days of weather data
- Statistical features (means, trends, variance)
- Metadata (location, season, date range)
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import statistics
from pymongo import MongoClient, ASCENDING
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / "env.master")

# Get MongoDB configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")

# Pattern configuration
PATTERN_WINDOW_HOURS = 96  # 4 days
PATTERN_SLIDE_HOURS = 24   # Create a new pattern every day


def calculate_trend(values: List[float]) -> str:
    """
    Calculate if a sequence is rising, falling, or stable.
    
    Args:
        values: List of numerical values
    
    Returns:
        "rising", "falling", or "stable"
    """
    if len(values) < 2:
        return "stable"
    
    # Calculate linear regression slope
    n = len(values)
    x = list(range(n))
    x_mean = sum(x) / n
    y_mean = sum(values) / n
    
    numerator = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
    denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
    
    if denominator == 0:
        return "stable"
    
    slope = numerator / denominator
    
    # Determine trend based on slope
    if slope > 0.1:
        return "rising"
    elif slope < -0.1:
        return "falling"
    else:
        return "stable"


def create_pattern_features(records: List[Dict]) -> Dict:
    """
    Extract features from a 4-day sequence of weather records.
    
    Args:
        records: List of weather records (96 hours)
    
    Returns:
        Dictionary of pattern features
    """
    # Extract values
    temps = [r['temperature'] for r in records]
    pressures = [r['pressure'] for r in records]
    humidities = [r['humidity'] for r in records]
    wind_speeds = [r['wind_speed'] for r in records]
    wind_directions = [r['wind_direction'] for r in records]
    precipitations = [r['precipitation'] for r in records]
    
    # Calculate statistics
    features = {
        # Temperature features
        "temp_mean": statistics.mean(temps),
        "temp_min": min(temps),
        "temp_max": max(temps),
        "temp_range": max(temps) - min(temps),
        "temp_stdev": statistics.stdev(temps) if len(temps) > 1 else 0,
        "temp_trend": calculate_trend(temps),
        "temp_start": temps[0],
        "temp_end": temps[-1],
        "temp_change": temps[-1] - temps[0],
        
        # Pressure features
        "pressure_mean": statistics.mean(pressures),
        "pressure_min": min(pressures),
        "pressure_max": max(pressures),
        "pressure_range": max(pressures) - min(pressures),
        "pressure_stdev": statistics.stdev(pressures) if len(pressures) > 1 else 0,
        "pressure_trend": calculate_trend(pressures),
        "pressure_start": pressures[0],
        "pressure_end": pressures[-1],
        "pressure_change": pressures[-1] - pressures[0],
        
        # Humidity features
        "humidity_mean": statistics.mean(humidities),
        "humidity_min": min(humidities),
        "humidity_max": max(humidities),
        "humidity_stdev": statistics.stdev(humidities) if len(humidities) > 1 else 0,
        "humidity_trend": calculate_trend(humidities),
        
        # Wind features
        "wind_speed_mean": statistics.mean(wind_speeds),
        "wind_speed_max": max(wind_speeds),
        "wind_speed_stdev": statistics.stdev(wind_speeds) if len(wind_speeds) > 1 else 0,
        
        # Precipitation features
        "precip_total": sum(precipitations),
        "precip_hours": sum(1 for p in precipitations if p > 0),
        "precip_max": max(precipitations),
        "precip_mean": statistics.mean([p for p in precipitations if p > 0]) if any(p > 0 for p in precipitations) else 0,
        
        # Weather conditions
        "conditions": [r['condition'] for r in records],
        "dominant_condition": max(set(r['condition'] for r in records), 
                                 key=[r['condition'] for r in records].count),
        "condition_changes": sum(1 for i in range(len(records)-1) 
                               if records[i]['condition'] != records[i+1]['condition']),
    }
    
    return features


def create_pattern_description(features: Dict, metadata: Dict) -> str:
    """
    Create a text description of the weather pattern for embedding.
    
    Args:
        features: Pattern features
        metadata: Pattern metadata
    
    Returns:
        Text description suitable for embedding
    """
    description = f"""Weather pattern in {metadata['location_name']} during {metadata['season']}.
Time period: {metadata['start_date']} to {metadata['end_date']}.

Temperature: {features['temp_trend']} from {features['temp_start']:.1f}°C to {features['temp_end']:.1f}°C.
Average: {features['temp_mean']:.1f}°C, Range: {features['temp_range']:.1f}°C.

Pressure: {features['pressure_trend']} from {features['pressure_start']:.1f} to {features['pressure_end']:.1f} hPa.
Change: {features['pressure_change']:.1f} hPa.

Humidity: {features['humidity_trend']}, average {features['humidity_mean']:.1f}%.

Wind: Average speed {features['wind_speed_mean']:.1f} m/s, maximum {features['wind_speed_max']:.1f} m/s.

Precipitation: {features['precip_total']:.1f}mm total over {features['precip_hours']} hours.

Dominant condition: {features['dominant_condition']}.
Condition stability: {4 - features['condition_changes']} (fewer changes = more stable).
"""
    
    return description


def create_patterns_for_station(collection, patterns_collection, station_id: str, station_name: str):
    """
    Create all patterns for a given weather station.
    
    Args:
        collection: Historical weather collection
        patterns_collection: Weather patterns collection
        station_id: Station identifier
        station_name: Human-readable station name
    """
    print(f"\n{'='*70}")
    print(f"📍 Creating patterns for: {station_name}")
    print('='*70)
    
    # Get date range for this station
    first_record = collection.find_one(
        {"station_id": station_id},
        sort=[("timestamp", ASCENDING)]
    )
    last_record = collection.find_one(
        {"station_id": station_id},
        sort=[("timestamp", -1)]
    )
    
    if not first_record or not last_record:
        print("  No records found")
        return
    
    start_date = first_record['timestamp']
    end_date = last_record['timestamp']
    
    print(f"Date range: {start_date} to {end_date}")
    
    # Calculate how many patterns we'll create
    total_hours = int((end_date - start_date).total_seconds() / 3600)
    num_patterns = (total_hours - PATTERN_WINDOW_HOURS) // PATTERN_SLIDE_HOURS + 1
    
    print(f"Expected patterns: ~{num_patterns:,}")
    
    patterns_created = 0
    patterns_skipped = 0
    
    # Slide through the data creating patterns
    current_start = start_date
    
    while current_start + timedelta(hours=PATTERN_WINDOW_HOURS) <= end_date:
        # Define pattern window
        pattern_end = current_start + timedelta(hours=PATTERN_WINDOW_HOURS)
        
        # Fetch records for this window
        records = list(collection.find({
            "station_id": station_id,
            "timestamp": {
                "$gte": current_start,
                "$lt": pattern_end
            }
        }).sort("timestamp", ASCENDING))
        
        # Check if we have enough records (should be 96 for hourly data)
        if len(records) < PATTERN_WINDOW_HOURS * 0.9:  # Allow 10% missing
            patterns_skipped += 1
            current_start += timedelta(hours=PATTERN_SLIDE_HOURS)
            continue
        
        # Create pattern features
        features = create_pattern_features(records)
        
        # Create pattern metadata
        pattern_id = f"{station_id}_{current_start.strftime('%Y%m%d_%H%M')}"
        
        metadata = {
            "pattern_id": pattern_id,
            "station_id": station_id,
            "location_name": station_name,
            "latitude": records[0]['latitude'],
            "longitude": records[0]['longitude'],
            "start_timestamp": current_start,
            "end_timestamp": pattern_end,
            "start_date": current_start.strftime('%Y-%m-%d'),
            "end_date": pattern_end.strftime('%Y-%m-%d'),
            "season": records[0]['season'],
            "month": current_start.month,
            "year": current_start.year,
            "duration_hours": PATTERN_WINDOW_HOURS,
            "num_records": len(records),
        }
        
        # Create text description for embedding
        description = create_pattern_description(features, metadata)
        
        # Create complete pattern document
        pattern_doc = {
            **metadata,
            **features,
            "description": description,
            "created_at": datetime.now()
        }
        
        # Upsert pattern to database
        patterns_collection.update_one(
            {"pattern_id": pattern_id},
            {"$set": pattern_doc},
            upsert=True
        )
        
        patterns_created += 1
        
        # Progress update every 100 patterns
        if patterns_created % 100 == 0:
            print(f"  Progress: {patterns_created:,} patterns created...")
        
        # Move to next window
        current_start += timedelta(hours=PATTERN_SLIDE_HOURS)
    
    print(f"\n Created: {patterns_created:,} patterns")
    print(f"⏭  Skipped: {patterns_skipped:,} patterns (insufficient data)")


def create_indexes(patterns_collection):
    """Create indexes for the patterns collection."""
    print("\n Creating indexes...")
    
    # Primary index on pattern_id
    patterns_collection.create_index([("pattern_id", ASCENDING)], unique=True, name="pattern_id_idx")
    
    # Index for station queries
    patterns_collection.create_index([("station_id", ASCENDING)], name="station_idx")
    
    # Index for date range queries
    patterns_collection.create_index([("start_timestamp", ASCENDING)], name="start_timestamp_idx")
    
    # Index for seasonal queries
    patterns_collection.create_index([
        ("season", ASCENDING),
        ("station_id", ASCENDING)
    ], name="season_station_idx")
    
    # Index for location-based queries
    patterns_collection.create_index([
        ("latitude", ASCENDING),
        ("longitude", ASCENDING)
    ], name="location_idx")
    
    print(" Indexes created")


def main():
    """Main execution."""
    print("=" * 70)
    print("🌦  Creating 4-Day Weather Patterns")
    print("=" * 70)
    print(f"\nPattern Configuration:")
    print(f"  Window: {PATTERN_WINDOW_HOURS} hours ({PATTERN_WINDOW_HOURS//24} days)")
    print(f"  Slide: {PATTERN_SLIDE_HOURS} hours ({PATTERN_SLIDE_HOURS//24} day)")
    
    # Connect to MongoDB
    print(f"\n🔌 Connecting to MongoDB at {MONGODB_URL}...")
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    
    historical_collection = db['historical_weather']
    patterns_collection = db['weather_patterns']
    
    # Check connection
    try:
        client.admin.command('ping')
        print(" MongoDB connected")
    except Exception as e:
        print(f" MongoDB connection failed: {e}")
        sys.exit(1)
    
    # Get record counts
    total_records = historical_collection.count_documents({})
    print(f" Historical records: {total_records:,}")
    
    # Stations to process
    stations = [
        ("NYC_001", "New York, NY"),
        ("LAX_001", "Los Angeles, CA")
    ]
    
    # Create patterns for each station
    for station_id, station_name in stations:
        create_patterns_for_station(
            historical_collection,
            patterns_collection,
            station_id,
            station_name
        )
    
    # Create indexes
    print(f"\n{'='*70}")
    create_indexes(patterns_collection)
    
    # Show summary
    print(f"\n{'='*70}")
    print(" Summary")
    print('='*70)
    
    total_patterns = patterns_collection.count_documents({})
    print(f"Total patterns created: {total_patterns:,}")
    
    # Show counts by station
    print("\n📈 Patterns by Location:")
    for station_id, station_name in stations:
        count = patterns_collection.count_documents({"station_id": station_id})
        print(f"  {station_name}: {count:,} patterns")
    
    # Show counts by season
    print("\n🍂 Patterns by Season:")
    for season in ["spring", "summer", "fall", "winter"]:
        count = patterns_collection.count_documents({"season": season})
        print(f"  {season.capitalize()}: {count:,} patterns")
    
    # Show sample pattern
    print("\n Sample Pattern:")
    sample = patterns_collection.find_one()
    if sample:
        print(f"  Pattern ID: {sample['pattern_id']}")
        print(f"  Location: {sample['location_name']}")
        print(f"  Date Range: {sample['start_date']} to {sample['end_date']}")
        print(f"  Season: {sample['season']}")
        print(f"  Temp: {sample['temp_mean']:.1f}°C ({sample['temp_trend']})")
        print(f"  Pressure: {sample['pressure_mean']:.1f} hPa ({sample['pressure_trend']})")
        print(f"  Precipitation: {sample['precip_total']:.1f}mm")
        print(f"  Dominant condition: {sample['dominant_condition']}")
    
    print("\n Pattern creation complete!")
    print("="*70)
    
    client.close()


if __name__ == "__main__":
    main()

