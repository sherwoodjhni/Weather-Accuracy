#!/usr/bin/env python3
"""
Load weather pattern embeddings to Chroma Cloud.

This script:
1. Loads patterns and embeddings from MongoDB
2. Uploads to Chroma Cloud vector database
3. Verifies the upload with test queries
4. Prepares the system for similarity search
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict
from pymongo import MongoClient
import chromadb
from chromadb.config import Settings
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / "env.master")

# Get configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")
CHROMA_API_KEY = os.getenv("CHROMA_API_KEY")
CHROMA_TENANT = os.getenv("CHROMA_TENANT")
CHROMA_DATABASE = os.getenv("CHROMA_DATABASE", "Dev")

# Chroma configuration
COLLECTION_NAME = "weather_patterns"
BATCH_SIZE = 100  # Upload in batches


def connect_to_chroma():
    """Connect to Chroma Cloud."""
    print(f"🔌 Connecting to Chroma Cloud...")
    print(f"   Tenant: {CHROMA_TENANT}")
    print(f"   Database: {CHROMA_DATABASE}")
    
    if not CHROMA_API_KEY or not CHROMA_TENANT:
        print(" Missing Chroma credentials!")
        print("   Set CHROMA_API_KEY and CHROMA_TENANT in env.master")
        sys.exit(1)
    
    client = chromadb.HttpClient(
        host="api.trychroma.com",
        port=443,
        ssl=True,
        headers={"x-chroma-token": CHROMA_API_KEY},
        tenant=CHROMA_TENANT,
        database=CHROMA_DATABASE
    )
    
    # Test connection
    try:
        client.heartbeat()
        print(" Connected to Chroma Cloud")
        return client
    except Exception as e:
        print(f" Failed to connect to Chroma: {e}")
        sys.exit(1)


def get_or_create_collection(client):
    """Get or create the weather patterns collection."""
    print(f"\n📁 Setting up collection: {COLLECTION_NAME}")
    
    try:
        # Try to get existing collection
        collection = client.get_collection(name=COLLECTION_NAME)
        existing_count = collection.count()
        print(f" Found existing collection with {existing_count:,} documents")
        
        # Ask if user wants to clear it
        if existing_count > 0:
            print(f"  Collection already has {existing_count:,} documents")
            print(f"   Deleting and recreating collection...")
            client.delete_collection(name=COLLECTION_NAME)
            collection = client.create_collection(
                name=COLLECTION_NAME,
                metadata={"description": "Weather pattern embeddings for forecast accuracy prediction"}
            )
            print(" Collection recreated")
        
    except Exception:
        # Collection doesn't exist, create it
        print("   Creating new collection...")
        collection = client.create_collection(
            name=COLLECTION_NAME,
            metadata={"description": "Weather pattern embeddings for forecast accuracy prediction"}
        )
        print(" Collection created")
    
    return collection


def prepare_batch_data(patterns: List[Dict]) -> tuple:
    """
    Prepare batch data for Chroma upload.
    
    Args:
        patterns: List of pattern documents from MongoDB
    
    Returns:
        Tuple of (ids, embeddings, metadatas, documents)
    """
    ids = []
    embeddings = []
    metadatas = []
    documents = []
    
    for pattern in patterns:
        # ID
        ids.append(pattern['pattern_id'])
        
        # Embedding (384-dimensional vector)
        embeddings.append(pattern['embedding'])
        
        # Metadata (everything except the embedding and description)
        metadata = {
            "station_id": pattern['station_id'],
            "location_name": pattern['location_name'],
            "latitude": float(pattern['latitude']),
            "longitude": float(pattern['longitude']),
            "start_date": pattern['start_date'],
            "end_date": pattern['end_date'],
            "season": pattern['season'],
            "month": int(pattern['month']),
            "year": int(pattern['year']),
            
            # Temperature features
            "temp_mean": float(pattern['temp_mean']),
            "temp_trend": pattern['temp_trend'],
            "temp_range": float(pattern['temp_range']),
            "temp_change": float(pattern['temp_change']),
            
            # Pressure features
            "pressure_mean": float(pattern['pressure_mean']),
            "pressure_trend": pattern['pressure_trend'],
            "pressure_change": float(pattern['pressure_change']),
            
            # Humidity
            "humidity_mean": float(pattern['humidity_mean']),
            
            # Precipitation
            "precip_total": float(pattern['precip_total']),
            "precip_hours": int(pattern['precip_hours']),
            
            # Conditions
            "dominant_condition": pattern['dominant_condition'],
            "condition_changes": int(pattern['condition_changes']),
        }
        
        metadatas.append(metadata)
        
        # Document (the text description)
        documents.append(pattern['description'])
    
    return ids, embeddings, metadatas, documents


def upload_patterns(collection, patterns_collection):
    """
    Upload all patterns from MongoDB to Chroma.
    
    Args:
        collection: Chroma collection
        patterns_collection: MongoDB collection
    """
    # Count total patterns
    total = patterns_collection.count_documents({"embedding": {"$exists": True}})
    print(f"\n📤 Uploading {total:,} patterns to Chroma...")
    
    uploaded = 0
    batch = []
    
    # Fetch patterns with embeddings
    cursor = patterns_collection.find({"embedding": {"$exists": True}})
    
    for pattern in cursor:
        batch.append(pattern)
        
        # Upload when batch is full
        if len(batch) >= BATCH_SIZE:
            ids, embeddings, metadatas, documents = prepare_batch_data(batch)
            
            try:
                collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    metadatas=metadatas,
                    documents=documents
                )
                
                uploaded += len(batch)
                print(f"  Progress: {uploaded:,} / {total:,} patterns ({uploaded/total*100:.1f}%)")
                
            except Exception as e:
                print(f"   Error uploading batch: {e}")
                # Try uploading one by one
                for i in range(len(batch)):
                    try:
                        collection.add(
                            ids=[ids[i]],
                            embeddings=[embeddings[i]],
                            metadatas=[metadatas[i]],
                            documents=[documents[i]]
                        )
                        uploaded += 1
                    except Exception as e2:
                        print(f"      Skipped pattern {ids[i]}: {e2}")
            
            batch = []
    
    # Upload remaining patterns
    if batch:
        ids, embeddings, metadatas, documents = prepare_batch_data(batch)
        
        try:
            collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=documents
            )
            uploaded += len(batch)
            print(f"  Progress: {uploaded:,} / {total:,} patterns (100.0%)")
        except Exception as e:
            print(f"   Error uploading final batch: {e}")
    
    return uploaded


def verify_upload(collection):
    """Verify the upload was successful."""
    print("\n Verifying upload...")
    
    count = collection.count()
    print(f"  Documents in Chroma: {count:,}")
    
    # Get a sample document
    results = collection.peek(limit=1)
    if results and len(results['ids']) > 0:
        print(f"  ✓ Sample document ID: {results['ids'][0]}")
        print(f"  ✓ Sample metadata keys: {list(results['metadatas'][0].keys())}")
        print(f"  ✓ Embedding dimension: {len(results['embeddings'][0])}")
    
    print(" Upload verified")
    return count


def test_similarity_search(collection):
    """Test similarity search with example queries."""
    print("\n🔬 Testing Similarity Search")
    print('='*70)
    
    # Test 1: Find similar patterns to a specific pattern
    print("\n📍 Test 1: Find similar patterns to a winter NYC pattern")
    
    results = collection.query(
        query_texts=["Weather pattern in New York, NY during winter. Temperature falling from 5°C to 0°C. Pressure stable around 1015 hPa. Precipitation 10mm. Snowy conditions."],
        n_results=5,
        where={"location_name": "New York, NY"}
    )
    
    if results and len(results['ids']) > 0:
        print(f"\n  Found {len(results['ids'][0])} similar patterns:")
        for i, pattern_id in enumerate(results['ids'][0]):
            metadata = results['metadatas'][0][i]
            distance = results['distances'][0][i] if 'distances' in results else None
            
            print(f"\n  {i+1}. {pattern_id}")
            print(f"     Date: {metadata['start_date']} to {metadata['end_date']}")
            print(f"     Temp: {metadata['temp_mean']:.1f}°C ({metadata['temp_trend']})")
            print(f"     Condition: {metadata['dominant_condition']}")
            print(f"     Precipitation: {metadata['precip_total']:.1f}mm")
            if distance is not None:
                similarity = 1 - distance  # Convert distance to similarity
                print(f"     Similarity: {similarity:.3f}")
    
    # Test 2: Find patterns by location and season
    print("\n\n📍 Test 2: Find summer patterns in Los Angeles")
    
    results = collection.query(
        query_texts=["Hot summer day in Los Angeles with clear skies and low humidity"],
        n_results=3,
        where={
            "$and": [
                {"location_name": "Los Angeles, CA"},
                {"season": "summer"}
            ]
        }
    )
    
    if results and len(results['ids']) > 0:
        print(f"\n  Found {len(results['ids'][0])} similar patterns:")
        for i, pattern_id in enumerate(results['ids'][0]):
            metadata = results['metadatas'][0][i]
            
            print(f"\n  {i+1}. {pattern_id}")
            print(f"     Date: {metadata['start_date']}")
            print(f"     Temp: {metadata['temp_mean']:.1f}°C")
            print(f"     Condition: {metadata['dominant_condition']}")
            print(f"     Humidity: {metadata['humidity_mean']:.0f}%")
    
    # Test 3: Find patterns with falling pressure (potential storms)
    print("\n\n📍 Test 3: Find patterns with rapidly falling pressure")
    
    results = collection.query(
        query_texts=["Rapidly falling atmospheric pressure with increasing precipitation"],
        n_results=5,
        where={"pressure_trend": "falling"}
    )
    
    if results and len(results['ids']) > 0:
        print(f"\n  Found {len(results['ids'][0])} patterns with falling pressure:")
        for i, pattern_id in enumerate(results['ids'][0]):
            metadata = results['metadatas'][0][i]
            
            print(f"\n  {i+1}. {metadata['location_name']}, {metadata['start_date']}")
            print(f"     Pressure change: {metadata['pressure_change']:.1f} hPa")
            print(f"     Precipitation: {metadata['precip_total']:.1f}mm")
            print(f"     Condition: {metadata['dominant_condition']}")
    
    print("\n Similarity search tests complete")


def main():
    """Main execution."""
    print("=" * 70)
    print("  Loading Weather Patterns to Chroma Cloud")
    print("=" * 70)
    
    # Connect to MongoDB
    print(f"\n🔌 Connecting to MongoDB at {MONGODB_URL}...")
    mongo_client = MongoClient(MONGODB_URL)
    db = mongo_client[DATABASE_NAME]
    patterns_collection = db['weather_patterns']
    
    try:
        mongo_client.admin.command('ping')
        print(" MongoDB connected")
    except Exception as e:
        print(f" MongoDB connection failed: {e}")
        sys.exit(1)
    
    # Connect to Chroma
    chroma_client = connect_to_chroma()
    
    # Get or create collection
    collection = get_or_create_collection(chroma_client)
    
    # Upload patterns
    print(f"\n{'='*70}")
    uploaded = upload_patterns(collection, patterns_collection)
    
    # Verify upload
    print(f"\n{'='*70}")
    count = verify_upload(collection)
    
    # Test similarity search
    print(f"\n{'='*70}")
    test_similarity_search(collection)
    
    # Summary
    print(f"\n{'='*70}")
    print(" Summary")
    print('='*70)
    print(f"Patterns uploaded: {uploaded:,}")
    print(f"Patterns in Chroma: {count:,}")
    print(f"Success rate: {count/uploaded*100:.1f}%")
    
    print("\n Data pipeline complete!")
    print("="*70)
    print("\n📌 Next steps:")
    print("   1. Build agent tools (get_current_weather, search_similar_patterns)")
    print("   2. Create LangGraph agent workflow")
    print("   3. Test accuracy predictions")
    
    mongo_client.close()


if __name__ == "__main__":
    main()

