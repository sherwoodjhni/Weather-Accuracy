#!/usr/bin/env python3
"""
End-to-end test of the complete data pipeline.

This script verifies that the entire data pipeline is working:
1. Historical weather data in MongoDB
2. Weather patterns extracted
3. Embeddings generated
4. Chroma vector database loaded
5. Similarity search functional
"""

import os
import sys
from pathlib import Path
from pymongo import MongoClient
import chromadb
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / "env.master")

# Configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")
CHROMA_API_KEY = os.getenv("CHROMA_API_KEY")
CHROMA_TENANT = os.getenv("CHROMA_TENANT")
CHROMA_DATABASE = os.getenv("CHROMA_DATABASE", "Dev")


def test_mongodb_connection():
    """Test MongoDB connection and data."""
    print("\n" + "="*70)
    print("TEST 1: MongoDB Historical Weather Data")
    print("="*70)
    
    try:
        client = MongoClient(MONGODB_URL)
        client.admin.command('ping')
        print(" MongoDB connection successful")
        
        db = client[DATABASE_NAME]
        collection = db['historical_weather']
        
        # Check record count
        count = collection.count_documents({})
        print(f" Historical weather records: {count:,}")
        
        if count < 30000:
            print(f"  Expected ~35,000 records, got {count:,}")
            return False
        
        # Check both cities exist
        nyc_count = collection.count_documents({"station_id": "NYC_001"})
        lax_count = collection.count_documents({"station_id": "LAX_001"})
        
        print(f" New York records: {nyc_count:,}")
        print(f" Los Angeles records: {lax_count:,}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f" MongoDB test failed: {e}")
        return False


def test_weather_patterns():
    """Test weather patterns in MongoDB."""
    print("\n" + "="*70)
    print("TEST 2: Weather Patterns")
    print("="*70)
    
    try:
        client = MongoClient(MONGODB_URL)
        db = client[DATABASE_NAME]
        collection = db['weather_patterns']
        
        # Check pattern count
        count = collection.count_documents({})
        print(f" Weather patterns: {count:,}")
        
        if count < 1400:
            print(f"  Expected ~1,454 patterns, got {count:,}")
            return False
        
        # Check patterns have required fields
        sample = collection.find_one({})
        required_fields = [
            'pattern_id', 'temp_mean', 'pressure_mean', 'humidity_mean',
            'temp_trend', 'pressure_trend', 'dominant_condition',
            'season', 'location_name'
        ]
        
        for field in required_fields:
            if field not in sample:
                print(f" Missing required field: {field}")
                return False
        
        print(f" All required fields present")
        
        client.close()
        return True
        
    except Exception as e:
        print(f" Pattern test failed: {e}")
        return False


def test_embeddings():
    """Test embeddings in MongoDB."""
    print("\n" + "="*70)
    print("TEST 3: Pattern Embeddings")
    print("="*70)
    
    try:
        client = MongoClient(MONGODB_URL)
        db = client[DATABASE_NAME]
        collection = db['weather_patterns']
        
        # Check embeddings exist
        with_embeddings = collection.count_documents({"embedding": {"$exists": True}})
        total = collection.count_documents({})
        
        print(f" Patterns with embeddings: {with_embeddings:,} / {total:,}")
        
        if with_embeddings < total:
            print(f"  Some patterns missing embeddings")
            return False
        
        # Check embedding dimensions
        sample = collection.find_one({"embedding": {"$exists": True}})
        embedding_dim = len(sample['embedding'])
        
        print(f" Embedding dimension: {embedding_dim}")
        
        if embedding_dim != 384:
            print(f"  Expected 384 dimensions, got {embedding_dim}")
            return False
        
        client.close()
        return True
        
    except Exception as e:
        print(f" Embedding test failed: {e}")
        return False


def test_chroma():
    """Test Chroma Cloud vector database."""
    print("\n" + "="*70)
    print("TEST 4: Chroma Vector Database")
    print("="*70)
    
    try:
        client = chromadb.HttpClient(
            host="api.trychroma.com",
            port=443,
            ssl=True,
            headers={"x-chroma-token": CHROMA_API_KEY},
            tenant=CHROMA_TENANT,
            database=CHROMA_DATABASE
        )
        
        client.heartbeat()
        print(" Chroma Cloud connection successful")
        
        # Get collection
        collection = client.get_collection(name="weather_patterns")
        count = collection.count()
        
        print(f" Patterns in Chroma: {count:,}")
        
        if count < 1400:
            print(f"  Expected ~1,454 patterns, got {count:,}")
            return False
        
        return True
        
    except Exception as e:
        print(f" Chroma test failed: {e}")
        return False


def test_similarity_search():
    """Test similarity search functionality."""
    print("\n" + "="*70)
    print("TEST 5: Similarity Search")
    print("="*70)
    
    try:
        client = chromadb.HttpClient(
            host="api.trychroma.com",
            port=443,
            ssl=True,
            headers={"x-chroma-token": CHROMA_API_KEY},
            tenant=CHROMA_TENANT,
            database=CHROMA_DATABASE
        )
        
        collection = client.get_collection(name="weather_patterns")
        
        # Test query
        results = collection.query(
            query_texts=["Cold winter day with snow in New York"],
            n_results=3,
            where={"location_name": "New York, NY"}
        )
        
        if not results or len(results['ids'][0]) == 0:
            print(" No results returned from query")
            return False
        
        print(f" Found {len(results['ids'][0])} similar patterns")
        
        # Print sample result
        sample_metadata = results['metadatas'][0][0]
        print(f"   Sample: {sample_metadata['location_name']}, {sample_metadata['start_date']}")
        print(f"   Temp: {sample_metadata['temp_mean']:.1f}°C, {sample_metadata['dominant_condition']}")
        
        return True
        
    except Exception as e:
        print(f" Similarity search test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("="*70)
    print("🧪 COMPLETE DATA PIPELINE TEST")
    print("="*70)
    
    tests = [
        ("MongoDB Historical Data", test_mongodb_connection),
        ("Weather Patterns", test_weather_patterns),
        ("Pattern Embeddings", test_embeddings),
        ("Chroma Vector Database", test_chroma),
        ("Similarity Search", test_similarity_search),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n {test_name} FAILED with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*70)
    print(" TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = " PASS" if result else " FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n{'='*70}")
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n ALL TESTS PASSED!")
        print(" Data pipeline is fully functional")
        print("\n📌 Ready for Phase 2: Agent Development")
        print("   Next: Build tools and create LangGraph agent")
        return 0
    else:
        print(f"\n  {total - passed} test(s) failed")
        print("   Review the errors above and fix issues")
        return 1


if __name__ == "__main__":
    sys.exit(main())

