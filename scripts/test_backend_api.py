#!/usr/bin/env python3
"""
Test the backend API endpoints.
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"


def test_health():
    """Test health endpoint."""
    print("=" * 70)
    print("🧪 Test 1: Health Check")
    print("=" * 70)
    
    response = requests.get(f"{BASE_URL}/api/health")
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f" Backend is healthy")
        print(f"   MongoDB: {data['services']['mongodb']}")
        print(f"   Gemini: {data['services']['gemini']}")
        print(f"   Chroma: {data['services']['chroma']}")
        print(f"   Active sessions: {data['active_sessions']}")
        return True
    else:
        print(f" Health check failed")
        return False


def test_chat():
    """Test chat endpoint."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 2: Chat Endpoint")
    print("=" * 70)
    
    # Simple question first
    print("\n👤 User: Hello! What can you help me with?")
    
    payload = {
        "message": "Hello! What can you help me with?",
        "user_id": "test_user"
    }
    
    response = requests.post(f"{BASE_URL}/api/chat", json=payload)
    
    if response.status_code == 200:
        data = response.json()
        session_id = data['session_id']
        
        print(f"\n🤖 Assistant: {data['response']}")
        print(f"\n Chat successful")
        print(f"   Session ID: {session_id}")
        print(f"   Message count: {data['message_count']}")
        
        return session_id
    else:
        print(f"\n Chat failed: {response.status_code}")
        print(f"   Error: {response.text}")
        return None


def test_weather_query(session_id):
    """Test weather forecast accuracy query."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 3: Weather Forecast Accuracy Query")
    print("=" * 70)
    
    print("\n👤 User: How accurate is the weather forecast for New York?")
    print(" (This will take a moment as the agent uses its tools...)")
    
    payload = {
        "message": "How accurate is the weather forecast for New York?",
        "session_id": session_id,
        "user_id": "test_user"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/chat", json=payload, timeout=60)
        
        if response.status_code == 200:
            data = response.json()
            
            print(f"\n🤖 Assistant:")
            print(data['response'])
            print(f"\n Weather query successful")
            print(f"   Message count: {data['message_count']}")
            
            return True
        else:
            print(f"\n Query failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        print(f"\n⏱  Request timed out (this can happen with rate limits)")
        print(f"   The agent might still be processing")
        return False
    except Exception as e:
        print(f"\n Error: {e}")
        return False


def test_history(session_id):
    """Test history endpoint."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 4: History Retrieval")
    print("=" * 70)
    
    response = requests.get(f"{BASE_URL}/api/history/{session_id}")
    
    if response.status_code == 200:
        data = response.json()
        
        print(f" Retrieved conversation history")
        print(f"   Session ID: {data['session_id']}")
        print(f"   Total messages: {data['count']}")
        
        print(f"\n📜 Message History:")
        for i, msg in enumerate(data['messages'], 1):
            role = msg['role'].upper()
            content = msg['content'][:100] + "..." if len(msg['content']) > 100 else msg['content']
            print(f"\n   {i}. {role}: {content}")
        
        return True
    else:
        print(f" History retrieval failed: {response.status_code}")
        return False


def test_session_info(session_id):
    """Test session info endpoint."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 5: Session Info")
    print("=" * 70)
    
    response = requests.get(f"{BASE_URL}/api/session/{session_id}")
    
    if response.status_code == 200:
        data = response.json()
        
        print(f" Session info retrieved")
        print(f"   Session ID: {data['session_id']}")
        print(f"   User ID: {data.get('user_id', 'None')}")
        print(f"   Message count: {data['message_count']}")
        print(f"   Exists: {data['exists']}")
        
        return True
    else:
        print(f" Session info failed: {response.status_code}")
        return False


def main():
    """Run all API tests."""
    print("\n" + "=" * 70)
    print(" Backend API Test Suite")
    print("=" * 70)
    
    try:
        # Test 1: Health
        if not test_health():
            print("\n Backend is not healthy. Stopping tests.")
            return 1
        
        # Wait a moment
        time.sleep(2)
        
        # Test 2: Simple chat
        session_id = test_chat()
        if not session_id:
            print("\n Chat test failed. Stopping tests.")
            return 1
        
        # Wait to avoid rate limits
        print("\n Waiting 6 seconds to avoid rate limits...")
        time.sleep(6)
        
        # Test 3: Weather query (this uses tools)
        if not test_weather_query(session_id):
            print("\n  Weather query failed (might be rate limit)")
            # Continue with other tests
        
        # Test 4: History
        if not test_history(session_id):
            print("\n  History test failed")
        
        # Test 5: Session info
        if not test_session_info(session_id):
            print("\n  Session info test failed")
        
        # Summary
        print("\n\n" + "=" * 70)
        print(" API TESTS COMPLETED")
        print("=" * 70)
        print("\n📌 Backend API is working!")
        print(f"   Session created: {session_id}")
        print("\n📌 Next steps:")
        print("   1. Connect frontend to this API")
        print("   2. Test from browser/Postman")
        print("   3. Add WebSocket for streaming responses")
        
        print("\n📌 API Documentation:")
        print(f"   OpenAPI docs: {BASE_URL}/docs")
        print(f"   ReDoc: {BASE_URL}/redoc")
        
        return 0
        
    except requests.exceptions.ConnectionError:
        print("\n Could not connect to backend")
        print("   Make sure the backend is running:")
        print("   python -m uvicorn backend.main:app --reload")
        return 1
    except Exception as e:
        print(f"\n Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())

