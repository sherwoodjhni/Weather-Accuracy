#!/usr/bin/env python3
"""
Simple MongoDB connection test script.
"""

import os
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv("/Users/sherwoodj/Documents/WorkProjects/Project for Bapu/WorkProject/backend/.env")

async def test_mongodb_connection():
    """Test MongoDB connection."""
    try:
        # Get MongoDB URL from environment
        mongodb_url = os.getenv("MONGODB_URL")
        database_name = os.getenv("DATABASE_NAME", "JaredsAiProject")
        
        if not mongodb_url:
            print(" MONGODB_URL not found in environment variables")
            return False
        
        print(f"🔗 Connecting to MongoDB...")
        print(f"   URL: {mongodb_url[:50]}...")
        print(f"   Database: {database_name}")
        
        # Determine if this is a local or cloud connection
        is_local = "localhost" in mongodb_url or "127.0.0.1" in mongodb_url
        
        # Create client with appropriate configuration
        if is_local:
            # Local MongoDB - no SSL needed
            client = AsyncIOMotorClient(
                mongodb_url,
                serverSelectionTimeoutMS=5000
            )
        else:
            # Cloud MongoDB - use SSL/TLS
            client = AsyncIOMotorClient(
                mongodb_url,
                tls=True,
                tlsAllowInvalidCertificates=False,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=10000,
                socketTimeoutMS=10000
            )
        
        # Test connection
        await client.admin.command('ping')
        print(" MongoDB connection successful!")
        
        # Get database
        db = client[database_name]
        
        # List collections
        collections = await db.list_collection_names()
        print(f" Collections in database: {collections}")
        
        # Get database stats
        stats = await db.command("dbStats")
        print(f"📈 Database stats:")
        print(f"   - Storage size: {stats.get('storageSize', 0)} bytes")
        print(f"   - Data size: {stats.get('dataSize', 0)} bytes")
        print(f"   - Index size: {stats.get('indexSize', 0)} bytes")
        
        # Close connection
        client.close()
        print("🔒 Connection closed successfully")
        
        return True
        
    except Exception as e:
        print(f" MongoDB connection failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing MongoDB Connection")
    print("=" * 50)
    
    success = asyncio.run(test_mongodb_connection())
    
    if success:
        print("\n MongoDB test completed successfully!")
    else:
        print("\n💥 MongoDB test failed!")
        exit(1)
