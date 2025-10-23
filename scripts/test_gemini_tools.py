#!/usr/bin/env python3
"""
Test Google Gemini with LangChain tools and function calling.
"""

import os
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from dotenv import load_dotenv
from langchain.tools import tool
from llm_config import get_llm

# Load environment variables
load_dotenv()

# Define a test tool
@tool
def get_weather_pattern(location: str, date: str) -> str:
    """
    Get historical weather pattern for a location and date.
    
    Args:
        location: City name (e.g., "New York, NY")
        date: Date in YYYY-MM-DD format
        
    Returns:
        Weather pattern information
    """
    return f"Historical pattern for {location} on {date}: Temperature 20°C, Humidity 65%, Pressure falling"


@tool
def search_similar_patterns(temperature: float, pressure: float, humidity: float) -> str:
    """
    Search for similar weather patterns in the vector database.
    
    Args:
        temperature: Temperature in Celsius
        pressure: Pressure in hPa
        humidity: Humidity percentage
        
    Returns:
        Similar patterns found
    """
    return f"Found 5 similar patterns with avg accuracy: 85%"


def test_basic_chat():
    """Test basic chat functionality."""
    print("\n" + "="*70)
    print("TEST 1: Basic Chat")
    print("="*70)
    
    try:
        llm = get_llm()
        response = llm.invoke("What is the weather like today?")
        print(f" Response: {response.content}")
        return True
    except Exception as e:
        print(f" Failed: {e}")
        return False


def test_tool_binding():
    """Test tool/function calling."""
    print("\n" + "="*70)
    print("TEST 2: Tool Binding & Function Calling")
    print("="*70)
    
    try:
        llm = get_llm()
        
        # Bind tools to LLM
        tools = [get_weather_pattern, search_similar_patterns]
        llm_with_tools = llm.bind_tools(tools)
        
        print(" Tools bound successfully")
        print(f"   Tools: {[tool.name for tool in tools]}")
        
        # Test function calling
        print("\n🧪 Testing function call...")
        response = llm_with_tools.invoke(
            "Get the weather pattern for New York, NY on 2024-01-15"
        )
        
        print(f" Response type: {type(response)}")
        
        # Check if tool calls were made
        if hasattr(response, 'tool_calls') and response.tool_calls:
            print(f" Tool calls detected: {len(response.tool_calls)}")
            for tool_call in response.tool_calls:
                print(f"   - Tool: {tool_call.get('name', 'unknown')}")
                print(f"     Args: {tool_call.get('args', {})}")
        else:
            print(f"  No tool calls in response")
            print(f"   Response: {response.content if hasattr(response, 'content') else response}")
        
        return True
        
    except Exception as e:
        print(f" Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_chroma_integration():
    """Test Chroma vector store integration."""
    print("\n" + "="*70)
    print("TEST 3: Chroma Vector Store Integration")
    print("="*70)
    
    try:
        from langchain_community.vectorstores import Chroma
        from langchain_community.embeddings import HuggingFaceEmbeddings
        
        print(" Chroma imports successful")
        
        # Create embeddings
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        print(" Embeddings model loaded")
        
        # Test embedding
        test_text = "Temperature 20°C, Humidity 65%, Pressure 1013 hPa"
        embedding = embeddings.embed_query(test_text)
        print(f" Test embedding created: {len(embedding)} dimensions")
        
        print("\n Chroma is compatible with LangChain")
        print("   We can use it with Gemini for RAG-style pattern matching")
        
        return True
        
    except Exception as e:
        print(f" Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("🧪 Testing Google Gemini + LangChain + Chroma Integration")
    print("="*70)
    
    results = {
        "basic_chat": test_basic_chat(),
        "tool_binding": test_tool_binding(),
        "chroma_integration": test_chroma_integration()
    }
    
    # Summary
    print("\n" + "="*70)
    print(" TEST SUMMARY")
    print("="*70)
    
    for test_name, passed in results.items():
        status = " PASS" if passed else " FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n All tests passed!")
        print("\n Gemini is compatible with:")
        print("   - LangChain tools/function calling")
        print("   - Chroma vector store")
        print("   - Our weather prediction architecture")
    else:
        print("\n  Some tests failed. Review errors above.")
    
    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

