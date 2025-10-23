#!/usr/bin/env python3
"""
Verify historical weather data in MongoDB.

This script queries the database and displays:
- Record counts by city
- Sample records
- Date ranges
- Data statistics
- Index information
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / "env.master")

# Get MongoDB configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")


def print_section(title):
    """Print a formatted section header."""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print('='*70)


def verify_data():
    """Verify the loaded data."""
    
    print("="*70)
    print("   MongoDB Data Verification")
    print("="*70)
    
    # Connect to MongoDB
    print(f"\n🔌 Connecting to {MONGODB_URL}...")
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    collection = db['historical_weather']
    
    try:
        client.admin.command('ping')
        print(" Connected successfully")
    except Exception as e:
        print(f" Connection failed: {e}")
        return
    
    # 1. Total document count
    print_section(" Document Counts")
    total = collection.count_documents({})
    print(f"Total documents: {total:,}")
    
    # Count by station
    stations = ["NYC_001", "LAX_001"]
    station_names = {
        "NYC_001": "New York, NY",
        "LAX_001": "Los Angeles, CA"
    }
    
    for station_id in stations:
        count = collection.count_documents({"station_id": station_id})
        print(f"  {station_names[station_id]}: {count:,} records")
    
    # 2. Date ranges
    print_section("📅 Date Ranges")
    for station_id in stations:
        oldest = collection.find_one(
            {"station_id": station_id},
            sort=[("timestamp", 1)]
        )
        newest = collection.find_one(
            {"station_id": station_id},
            sort=[("timestamp", -1)]
        )
        
        if oldest and newest:
            print(f"\n{station_names[station_id]}:")
            print(f"  Oldest: {oldest['timestamp']}")
            print(f"  Newest: {newest['timestamp']}")
            
            # Calculate time span
            duration = newest['timestamp'] - oldest['timestamp']
            print(f"  Duration: {duration.days} days")
    
    # 3. Sample records
    print_section(" Sample Records")
    for station_id in stations:
        print(f"\n{station_names[station_id]} - Latest Record:")
        sample = collection.find_one(
            {"station_id": station_id},
            sort=[("timestamp", -1)]
        )
        
        if sample:
            print(f"  Timestamp: {sample['timestamp']}")
            print(f"  Temperature: {sample['temperature']}°C")
            print(f"  Humidity: {sample['humidity']}%")
            print(f"  Pressure: {sample['pressure']} hPa")
            print(f"  Wind Speed: {sample['wind_speed']:.2f} m/s")
            print(f"  Wind Direction: {sample['wind_direction']}°")
            print(f"  Condition: {sample['condition']}")
            print(f"  Precipitation: {sample['precipitation']} mm")
            print(f"  Season: {sample['season']}")
            print(f"  Location: ({sample['latitude']}, {sample['longitude']})")
    
    # 4. Data statistics
    print_section("📈 Temperature Statistics")
    for station_id in stations:
        pipeline = [
            {"$match": {"station_id": station_id}},
            {"$group": {
                "_id": None,
                "avg_temp": {"$avg": "$temperature"},
                "min_temp": {"$min": "$temperature"},
                "max_temp": {"$max": "$temperature"},
                "avg_humidity": {"$avg": "$humidity"},
                "avg_pressure": {"$avg": "$pressure"}
            }}
        ]
        
        result = list(collection.aggregate(pipeline))
        if result:
            stats = result[0]
            print(f"\n{station_names[station_id]}:")
            print(f"  Average Temperature: {stats['avg_temp']:.2f}°C")
            print(f"  Min Temperature: {stats['min_temp']:.2f}°C")
            print(f"  Max Temperature: {stats['max_temp']:.2f}°C")
            print(f"  Average Humidity: {stats['avg_humidity']:.2f}%")
            print(f"  Average Pressure: {stats['avg_pressure']:.2f} hPa")
    
    # 5. Weather conditions distribution
    print_section("🌦  Weather Conditions Distribution")
    for station_id in stations:
        print(f"\n{station_names[station_id]}:")
        pipeline = [
            {"$match": {"station_id": station_id}},
            {"$group": {
                "_id": "$condition",
                "count": {"$sum": 1}
            }},
            {"$sort": {"count": -1}}
        ]
        
        conditions = list(collection.aggregate(pipeline))
        for cond in conditions:
            percentage = (cond['count'] / total) * 100
            print(f"  {cond['_id']:12s}: {cond['count']:5,} ({percentage:5.2f}%)")
    
    # 6. Seasonal distribution
    print_section("🍂 Seasonal Distribution")
    for station_id in stations:
        print(f"\n{station_names[station_id]}:")
        pipeline = [
            {"$match": {"station_id": station_id}},
            {"$group": {
                "_id": "$season",
                "count": {"$sum": 1},
                "avg_temp": {"$avg": "$temperature"}
            }},
            {"$sort": {"_id": 1}}
        ]
        
        seasons = list(collection.aggregate(pipeline))
        for season in seasons:
            print(f"  {season['_id']:8s}: {season['count']:5,} records, "
                  f"avg temp: {season['avg_temp']:5.2f}°C")
    
    # 7. Precipitation statistics
    print_section("💧 Precipitation Statistics")
    for station_id in stations:
        pipeline = [
            {"$match": {
                "station_id": station_id,
                "precipitation": {"$gt": 0}
            }},
            {"$group": {
                "_id": None,
                "total_precip": {"$sum": "$precipitation"},
                "avg_precip": {"$avg": "$precipitation"},
                "max_precip": {"$max": "$precipitation"},
                "hours_with_rain": {"$sum": 1}
            }}
        ]
        
        result = list(collection.aggregate(pipeline))
        if result:
            stats = result[0]
            print(f"\n{station_names[station_id]}:")
            print(f"  Hours with precipitation: {stats['hours_with_rain']:,}")
            print(f"  Total precipitation: {stats['total_precip']:.2f} mm")
            print(f"  Average (when raining): {stats['avg_precip']:.2f} mm/hour")
            print(f"  Max hourly: {stats['max_precip']:.2f} mm")
    
    # 8. Index information
    print_section(" Database Indexes")
    indexes = collection.list_indexes()
    for idx in indexes:
        print(f"\nIndex: {idx['name']}")
        print(f"  Keys: {idx['key']}")
        if 'unique' in idx:
            print(f"  Unique: {idx['unique']}")
    
    # 9. Data quality checks
    print_section(" Data Quality Checks")
    
    # Check for null values
    null_temp = collection.count_documents({"temperature": None})
    null_humidity = collection.count_documents({"humidity": None})
    null_pressure = collection.count_documents({"pressure": None})
    
    print(f"Records with null temperature: {null_temp}")
    print(f"Records with null humidity: {null_humidity}")
    print(f"Records with null pressure: {null_pressure}")
    
    # Check for out-of-range values
    invalid_humidity = collection.count_documents({
        "$or": [
            {"humidity": {"$lt": 0}},
            {"humidity": {"$gt": 100}}
        ]
    })
    print(f"Records with invalid humidity (outside 0-100): {invalid_humidity}")
    
    # Check for duplicate timestamps per station
    print("\nChecking for duplicate timestamps...")
    for station_id in stations:
        pipeline = [
            {"$match": {"station_id": station_id}},
            {"$group": {
                "_id": "$timestamp",
                "count": {"$sum": 1}
            }},
            {"$match": {"count": {"$gt": 1}}}
        ]
        
        duplicates = list(collection.aggregate(pipeline))
        if duplicates:
            print(f"  {station_names[station_id]}: {len(duplicates)} duplicate timestamps found")
        else:
            print(f"  {station_names[station_id]}: ✓ No duplicates")
    
    print("\n" + "="*70)
    print("   Verification Complete!")
    print("="*70 + "\n")
    
    client.close()


if __name__ == "__main__":
    verify_data()

