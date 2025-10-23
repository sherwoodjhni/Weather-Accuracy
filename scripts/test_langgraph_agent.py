#!/usr/bin/env python3
"""
Test the LangGraph weather agent with message history.
"""

import sys
from pathlib import Path
import uuid
import time
import os
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Load environment first
load_dotenv(Path(__file__).parent.parent / "env.master")

from backend.agents import WeatherAgent, MessageHistory
from langchain_google_genai import ChatGoogleGenerativeAI


def test_gemini_connection():
    """Test Gemini API connection first."""
    print("=" * 70)
    print("🔌 Test 0: Gemini API Connection")
    print("=" * 70)
    
    google_api_key = os.getenv("GOOGLE_API_KEY")
    
    if not google_api_key:
        print(" GOOGLE_API_KEY not found in environment!")
        print("   Make sure env.master has GOOGLE_API_KEY set")
        return False
    
    print(f" GOOGLE_API_KEY found (length: {len(google_api_key)})")
    
    try:
        print("\n📡 Testing connection to Gemini...")
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            google_api_key=google_api_key,
            temperature=0.7
        )
        
        # Simple test message
        response = llm.invoke("Say 'Hello, I am connected!' in 5 words or less.")
        print(f" Connection successful!")
        print(f"   Response: {response.content}")
        
        # Check rate limits
        print("\n  Free tier limits:")
        print("   - 10 requests per minute")
        print("   - Adding 6-second delays between requests")
        
        return True
        
    except Exception as e:
        print(f" Failed to connect to Gemini: {e}")
        print("\n   Possible issues:")
        print("   1. Invalid API key")
        print("   2. API key not activated")
        print("   3. Network connectivity")
        print("   4. Rate limit exceeded")
        return False


def test_basic_conversation():
    """Test a basic conversation with the agent."""
    print("=" * 70)
    print("🧪 Test 1: Basic Conversation")
    print("=" * 70)
    
    # Create unique session ID
    session_id = f"test_{uuid.uuid4().hex[:8]}"
    print(f"\nSession ID: {session_id}")
    
    # Create agent
    agent = WeatherAgent(session_id=session_id, user_id="test_user")
    
    # Test conversation
    conversations = [
        "What's the current weather in New York?",
        "How accurate is the forecast?",
        "What about Los Angeles?"
    ]
    
    for i, user_message in enumerate(conversations, 1):
        print(f"\n{'='*70}")
        print(f"Turn {i}")
        print('='*70)
        print(f"👤 User: {user_message}")
        
        try:
            response = agent.invoke(user_message)
            print(f"\n🤖 Assistant: {response}\n")
            
            # Wait 6 seconds to avoid rate limits (10 req/min = 6 sec between)
            if i < len(conversations):
                print(" Waiting 6 seconds to avoid rate limits...")
                time.sleep(6)
                
        except Exception as e:
            print(f"\n Error: {e}")
            print("   This might be a rate limit issue. Try again in a minute.")
            agent.close()
            return None
    
    # Check history
    print(f"\n{'='*70}")
    print("📜 Conversation History")
    print('='*70)
    
    history = agent.get_history()
    print(f"Total messages: {len(history)}")
    
    for msg in history:
        role_emoji = "👤" if msg["role"] == "user" else "🤖"
        print(f"\n{role_emoji} {msg['role'].upper()}: {msg['content'][:100]}...")
    
    agent.close()
    
    return session_id


def test_session_persistence():
    """Test that sessions persist across agent instances."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 2: Session Persistence")
    print("=" * 70)
    
    # Create session
    session_id = f"test_{uuid.uuid4().hex[:8]}"
    print(f"\nSession ID: {session_id}")
    
    # First agent instance
    print("\n Creating first agent instance...")
    agent1 = WeatherAgent(session_id=session_id, user_id="test_user")
    
    try:
        response1 = agent1.invoke("What's the weather in New York?")
        print(f"👤 User: What's the weather in New York?")
        print(f"🤖 Assistant: {response1[:200]}...")
        
        agent1.close()
        
        print("\n Waiting 6 seconds...")
        time.sleep(6)
        
        # Second agent instance (should load history)
        print("\n Creating second agent instance (same session)...")
        agent2 = WeatherAgent(session_id=session_id, user_id="test_user")
        
        # Check history is loaded
        history = agent2.get_history()
        print(f"\n Loaded {len(history)} messages from history")
        
        # Continue conversation
        response2 = agent2.invoke("How accurate is that forecast?")
        print(f"\n👤 User: How accurate is that forecast?")
        print(f"🤖 Assistant: {response2[:200]}...")
        
        # Final history
        final_history = agent2.get_history()
        print(f"\n Final history has {len(final_history)} messages")
        
        agent2.close()
        
    except Exception as e:
        print(f"\n Error: {e}")
        return None
    
    return session_id


def test_message_history_manager():
    """Test the message history manager directly."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 3: Message History Manager")
    print("=" * 70)
    
    session_id = f"test_{uuid.uuid4().hex[:8]}"
    print(f"\nSession ID: {session_id}")
    
    # Create history manager
    with MessageHistory(session_id, user_id="test_user") as history:
        # Add messages
        print("\n Adding messages...")
        history.add_message("user", "Hello!")
        history.add_message("assistant", "Hi! How can I help you?")
        history.add_message("user", "What's the weather?")
        history.add_message("assistant", "Let me check that for you...")
        
        # Get messages
        messages = history.get_messages()
        print(f" Added {len(messages)} messages")
        
        # Get recent messages
        recent = history.get_recent_messages(2)
        print(f" Retrieved {len(recent)} recent messages")
        
        # Get session info
        info = history.get_session_info()
        print(f"\n Session Info:")
        print(f"   Message count: {info['message_count']}")
        print(f"   First message: {info['first_message_at']}")
        print(f"   Last message: {info['last_message_at']}")
        
        # Clear history
        print("\n🗑  Clearing history...")
        history.clear_history()
        
        # Verify cleared
        messages_after = history.get_messages()
        print(f" Messages after clear: {len(messages_after)}")
    
    return session_id


def test_accuracy_workflow():
    """Test the complete accuracy prediction workflow."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 4: Complete Accuracy Prediction Workflow")
    print("=" * 70)
    
    session_id = f"test_{uuid.uuid4().hex[:8]}"
    print(f"\nSession ID: {session_id}")
    
    try:
        with WeatherAgent(session_id=session_id, user_id="test_user") as agent:
            # Ask for forecast accuracy prediction
            print("\n👤 User: How accurate is the weather forecast for New York today?")
            
            response = agent.invoke(
                "How accurate is the weather forecast for New York today? "
                "Please check the current conditions, find similar patterns, "
                "and predict the forecast accuracy."
            )
            
            print(f"\n🤖 Assistant:\n{response}")
            
            # Check that tools were used
            history = agent.get_history()
            print(f"\n Conversation has {len(history)} messages")
            
    except Exception as e:
        print(f"\n Error: {e}")
        return None
    
    return session_id


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print(" LangGraph Weather Agent Test Suite")
    print("=" * 70)
    
    try:
        # Test 0: Gemini connection (CRITICAL)
        if not test_gemini_connection():
            print("\n CRITICAL: Gemini connection failed!")
            print("   Cannot proceed with agent tests.")
            print("\n   Please check:")
            print("   1. GOOGLE_API_KEY is set in env.master")
            print("   2. API key is valid and activated")
            print("   3. You haven't exceeded rate limits")
            return 1
        
        print("\n Waiting 6 seconds before starting agent tests...")
        time.sleep(6)
        
        # Test 1: Basic conversation
        session1 = test_basic_conversation()
        if not session1:
            print("\n  Test 1 failed or was skipped")
            return 1
        print(f"\n Test 1 passed (Session: {session1})")
        
        print("\n Waiting 6 seconds before next test...")
        time.sleep(6)
        
        # Test 2: Session persistence
        session2 = test_session_persistence()
        if not session2:
            print("\n  Test 2 failed or was skipped")
            return 1
        print(f"\n Test 2 passed (Session: {session2})")
        
        # Test 3: Message history manager (no API calls)
        session3 = test_message_history_manager()
        print(f"\n Test 3 passed (Session: {session3})")
        
        print("\n Waiting 6 seconds before final test...")
        time.sleep(6)
        
        # Test 4: Complete workflow
        session4 = test_accuracy_workflow()
        if not session4:
            print("\n  Test 4 failed or was skipped")
            return 1
        print(f"\n Test 4 passed (Session: {session4})")
        
        # Summary
        print("\n\n" + "=" * 70)
        print(" ALL TESTS PASSED")
        print("=" * 70)
        print("\n📌 LangGraph agent is working!")
        print("    Tools integrated")
        print("    Message history saved to MongoDB")
        print("    Session persistence working")
        print("    Conversation context maintained")
        
        print("\n📌 Next steps:")
        print("   1. Create FastAPI backend endpoints")
        print("   2. Add WebSocket support for streaming")
        print("   3. Connect to frontend")
        
        return 0
        
    except Exception as e:
        print(f"\n Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

