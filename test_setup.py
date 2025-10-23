#!/usr/bin/env python3
"""
Test script to verify the weather prediction system setup.
"""

import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

def test_imports():
    """Test if all required packages can be imported."""
    print("🧪 Testing Package Imports...")
    
    try:
        # Core Framework
        import fastapi
        import uvicorn
        import pydantic
        print(" FastAPI, Uvicorn, Pydantic")
        
        # LangGraph and AI
        import langgraph
        import langchain
        import openai
        print(" LangGraph, LangChain, OpenAI")
        
        # Database
        import motor
        import pymongo
        import beanie
        print(" MongoDB (Motor, PyMongo, Beanie)")
        
        # Vector Store
        import chromadb
        import sentence_transformers
        print(" ChromaDB, Sentence Transformers")
        
        # Data Processing
        import pandas
        import numpy
        import requests
        print(" Pandas, NumPy, Requests")
        
        # Weather APIs
        import python_weather
        import pyowm
        print(" Weather APIs")
        
        # Machine Learning
        import sklearn
        import scipy
        print(" Scikit-learn, SciPy")
        
        print("\n All packages imported successfully!")
        return True
        
    except ImportError as e:
        print(f" Import error: {e}")
        return False

def test_versions():
    """Test package versions."""
    print("\n Package Versions:")
    
    packages = [
        ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"),
        ("pydantic", "pydantic"),
        ("langgraph", "langgraph"),
        ("langchain", "langchain"),
        ("openai", "openai"),
        ("motor", "motor"),
        ("pymongo", "pymongo"),
        ("beanie", "beanie"),
        ("chromadb", "chromadb"),
        ("pandas", "pandas"),
        ("numpy", "numpy"),
        ("sklearn", "scikit-learn"),
        ("scipy", "scipy")
    ]
    
    for import_name, package_name in packages:
        try:
            module = __import__(import_name)
            version = getattr(module, '__version__', 'Unknown')
            print(f"  {package_name}: {version}")
        except ImportError:
            print(f"  {package_name}: Not installed")

def test_config():
    """Test configuration loading."""
    print("\n⚙  Testing Configuration...")
    
    try:
        from config import settings
        print(" Configuration loaded successfully")
        print(f"  Database: {settings.mongodb_url}")
        print(f"  App Name: {settings.app_name}")
        return True
    except ImportError as e:
        print(f" Configuration error: {e}")
        return False

def test_database_models():
    """Test database models."""
    print("\n🗄  Testing Database Models...")
    
    try:
        from models.database import WeatherStation, HistoricalWeather, WeatherForecast
        print(" Database models imported successfully")
        return True
    except ImportError as e:
        print(f" Database models error: {e}")
        return False

def main():
    """Main test function."""
    print("🧪 Weather Prediction Agent - Setup Test")
    print("=" * 50)
    
    # Test 1: Package imports
    imports_ok = test_imports()
    if not imports_ok:
        print("\n Package import test failed.")
        return False
    
    # Test 2: Package versions
    test_versions()
    
    # Test 3: Configuration
    config_ok = test_config()
    if not config_ok:
        print("\n  Configuration test failed (this is expected if .env is not set up)")
    
    # Test 4: Database models
    models_ok = test_database_models()
    if not models_ok:
        print("\n Database models test failed.")
        return False
    
    print("\n Setup test completed successfully!")
    print("\nNext steps:")
    print("1. Set up your .env file with API keys")
    print("2. Start MongoDB (local or cloud)")
    print("3. Run: python scripts/init_database.py")
    print("4. Start the backend: python -m uvicorn api.main:app --reload")
    
    return True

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
