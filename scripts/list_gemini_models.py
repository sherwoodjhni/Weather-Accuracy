#!/usr/bin/env python3
"""
List available Gemini models
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv("/Users/sherwoodj/Documents/WorkProjects/Project for Bapu/WorkProject/backend/.env")

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    print(" GOOGLE_API_KEY not set")
    exit(1)

print(f"🔑 Using API key: {api_key[:20]}...")
print("\n Available Gemini Models:\n")

genai.configure(api_key=api_key)

try:
    for model in genai.list_models():
        if 'generateContent' in model.supported_generation_methods:
            print(f" {model.name}")
            print(f"   Display Name: {model.display_name}")
            print(f"   Description: {model.description}")
            print(f"   Methods: {', '.join(model.supported_generation_methods)}")
            print()
except Exception as e:
    print(f" Error listing models: {e}")

