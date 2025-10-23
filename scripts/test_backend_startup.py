#!/usr/bin/env python3
"""
Test if the backend can start up properly.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Load environment
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / "env.master")


def test_imports():
    """Test that all imports work."""
    print("=" * 70)
    print("🧪 Test 1: Import Testing")
    print("=" * 70)
    
    try:
        print("\n Testing FastAPI...")
        from fastapi import FastAPI
        print(" FastAPI imported")
        
        print("\n Testing LangChain...")
        from langchain_core.messages import HumanMessage
        print(" LangChain imported")
        
        print("\n Testing LangGraph...")
        from langgraph.graph import StateGraph
        print(" LangGraph imported")
        
        print("\n Testing Gemini...")
        from langchain_google_genai import ChatGoogleGenerativeAI
        print(" Gemini imported")
        
        print("\n Testing our modules...")
        from backend.agents import WeatherAgent, MessageHistory
        from backend.tools import get_current_weather, search_similar_patterns, calculate_accuracy
        print(" Our modules imported")
        
        return True
        
    except ImportError as e:
        print(f"\n Import error: {e}")
        return False


def test_environment():
    """Test environment variables."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 2: Environment Variables")
    print("=" * 70)
    
    required_vars = [
        "MONGODB_URL",
        "DATABASE_NAME",
        "GOOGLE_API_KEY",
        "CHROMA_API_KEY",
        "CHROMA_TENANT",
        "CHROMA_DATABASE"
    ]
    
    all_present = True
    
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Show partial value for API keys
            if "KEY" in var or "API" in var:
                display = f"{value[:10]}...{value[-4:]}" if len(value) > 14 else "***"
            else:
                display = value
            print(f" {var}: {display}")
        else:
            print(f" {var}: NOT SET")
            all_present = False
    
    return all_present


def test_backend_module():
    """Test that backend module loads."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 3: Backend Module")
    print("=" * 70)
    
    try:
        print("\n Loading backend.main...")
        from backend import main
        print(" Backend main module loaded")
        
        print("\n Checking FastAPI app...")
        app = main.app
        print(f" FastAPI app created: {app.title}")
        
        print("\n Checking routes...")
        routes = [route.path for route in app.routes]
        print(f" Found {len(routes)} routes:")
        for route in routes:
            if not route.startswith("/openapi") and not route.startswith("/docs"):
                print(f"   - {route}")
        
        return True
        
    except Exception as e:
        print(f"\n Error loading backend: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_agent_creation():
    """Test creating an agent instance."""
    print("\n\n" + "=" * 70)
    print("🧪 Test 4: Agent Creation")
    print("=" * 70)
    
    try:
        print("\n🤖 Creating WeatherAgent...")
        from backend.agents import WeatherAgent
        
        session_id = "test_startup"
        agent = WeatherAgent(session_id=session_id, user_id="test")
        
        print(" Agent created successfully")
        print(f"   Session ID: {agent.session_id}")
        print(f"   Tools: {len(agent.tools)}")
        
        # Clean up
        agent.message_history.clear_history()
        agent.close()
        
        return True
        
    except Exception as e:
        print(f"\n Error creating agent: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all startup tests."""
    print("\n" + "=" * 70)
    print(" Backend Startup Test")
    print("=" * 70)
    
    tests = [
        ("Imports", test_imports),
        ("Environment", test_environment),
        ("Backend Module", test_backend_module),
        ("Agent Creation", test_agent_creation)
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
    print("\n\n" + "=" * 70)
    print(" TEST SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = " PASS" if result else " FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n{'='*70}")
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n Backend is ready to start!")
        print("\n📌 To start the backend:")
        print("   cd backend && uvicorn main:app --reload")
        print("\n   Or from project root:")
        print("   python -m uvicorn backend.main:app --reload")
        return 0
    else:
        print(f"\n  {total - passed} test(s) failed")
        print("   Fix the errors above before starting the backend")
        return 1


if __name__ == "__main__":
    sys.exit(main())

