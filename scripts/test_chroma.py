#!/usr/bin/env python3
"""
Test script to verify Chroma Cloud connection.
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv("/Users/sherwoodj/Documents/WorkProjects/Project for Bapu/WorkProject/backend/.env")

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

def test_chroma_connection():
    """Test Chroma Cloud connection."""
    print("🔗 Testing Chroma Cloud Connection...")
    
    try:
        from data.chroma_client import chroma_client
        
        # Test basic connection
        stats = chroma_client.get_collection_stats()
        print(f" Chroma connection successful!")
        print(f"   Collection: {stats.get('collection_name', 'N/A')}")
        print(f"   Total patterns: {stats.get('total_patterns', 0)}")
        print(f"   Client type: {stats.get('client_type', 'N/A')}")
        
        # Test adding a sample pattern
        sample_embedding = [0.1, 0.2, 0.3, 0.4, 0.5]  # Dummy embedding
        sample_metadata = {
            "location": "New York, NY",
            "season": "winter",
            "pattern_type": "cold_front",
            "accuracy": 0.85
        }
        
        chroma_client.add_weather_pattern(
            pattern_id="test_pattern_001",
            embedding=sample_embedding,
            metadata=sample_metadata
        )
        
        # Test similarity search
        similar_patterns = chroma_client.find_similar_patterns(
            query_embedding=sample_embedding,
            n_results=3
        )
        
        print(f" Sample pattern added and search successful!")
        print(f"   Found {len(similar_patterns.get('ids', [[]])[0])} similar patterns")
        
        return True
        
    except Exception as e:
        print(f" Chroma connection failed: {e}")
        return False

def main():
    """Main test function."""
    print("🧪 Chroma Cloud Connection Test")
    print("=" * 40)
    
    # Check if environment variables are set
    required_vars = ['CHROMA_API_KEY', 'CHROMA_TENANT', 'CHROMA_DATABASE']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f" Missing environment variables: {', '.join(missing_vars)}")
        print("   Please set up your .env file with Chroma credentials")
        return False
    
    success = test_chroma_connection()
    
    if success:
        print("\n Chroma Cloud setup complete!")
        print("   Your vector store is ready for weather pattern similarity search")
    else:
        print("\n Chroma setup failed. Please check your credentials.")
    
    return success

if __name__ == "__main__":
    try:
        success = main()
        if not success:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⏹  Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n Unexpected error: {e}")
        sys.exit(1)
