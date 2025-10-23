#!/usr/bin/env python3
"""
Query random days from the historical weather database.
"""

import os
import sys
import random
from pathlib import Path
from datetime import datetime, timedelta
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / "env.master")

# Get MongoDB configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")


def query_random_days(num_days=3):
    """Query random days from the database."""
    
    print("="*70)
    print("  🎲 Random Day Queries")
    print("="*70)
    
    # Connect to MongoDB
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    collection = db['historical_weather']
    
    # Generate random dates between 2023-01-01 and 2024-12-31
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2024, 12, 31)
    date_range = (end_date - start_date).days
    
    random_dates = []
    for _ in range(num_days):
        random_days = random.randint(0, date_range)
        random_date = start_date + timedelta(days=random_days)
        random_dates.append(random_date)
    
    random_dates.sort()
    
    # Query each random date
    for date in random_dates:
        print(f"\n{'='*70}")
        print(f"  📅 {date.strftime('%B %d, %Y')} ({date.strftime('%A')})")
        print('='*70)
        
        # Get records for this day
        day_start = datetime(date.year, date.month, date.day, 0, 0, 0)
        day_end = datetime(date.year, date.month, date.day, 23, 59, 59)
        
        # Query both cities
        for station_id, station_name in [("NYC_001", "New York, NY"), ("LAX_001", "Los Angeles, CA")]:
            print(f"\n🌍 {station_name}")
            print("-" * 70)
            
            records = list(collection.find({
                "station_id": station_id,
                "timestamp": {"$gte": day_start, "$lte": day_end}
            }).sort("timestamp", 1).limit(24))
            
            if not records:
                print("    No records found")
                continue
            
            print(f"  Records found: {len(records)}")
            
            # Show hourly summary
            print("\n  Hourly conditions:")
            print("  Time  | Temp  | Humid | Press  | Wind | Condition  | Precip")
            print("  " + "-" * 65)
            
            for record in records[::3]:  # Show every 3 hours
                time_str = record['timestamp'].strftime('%H:%M')
                temp = f"{record['temperature']:5.1f}°C"
                humid = f"{record['humidity']:3.0f}%"
                press = f"{record['pressure']:6.1f}"
                wind = f"{record['wind_speed']:4.1f}"
                condition = f"{record['condition']:10s}"
                precip = f"{record['precipitation']:4.1f}mm"
                
                print(f"  {time_str} | {temp} | {humid} | {press} | {wind} | {condition} | {precip}")
            
            # Calculate daily statistics
            temps = [r['temperature'] for r in records]
            humids = [r['humidity'] for r in records]
            precips = [r['precipitation'] for r in records]
            
            print("\n  Daily Summary:")
            print(f"    Temperature: {min(temps):.1f}°C to {max(temps):.1f}°C (avg: {sum(temps)/len(temps):.1f}°C)")
            print(f"    Humidity: {min(humids):.0f}% to {max(humids):.0f}% (avg: {sum(humids)/len(humids):.0f}%)")
            print(f"    Total precipitation: {sum(precips):.1f}mm")
            
            # Most common condition
            conditions = [r['condition'] for r in records]
            most_common = max(set(conditions), key=conditions.count)
            print(f"    Most common condition: {most_common}")
            print(f"    Season: {records[0]['season']}")
    
    print("\n" + "="*70)
    print("   Query Complete")
    print("="*70 + "\n")
    
    client.close()


if __name__ == "__main__":
    query_random_days(num_days=3)

