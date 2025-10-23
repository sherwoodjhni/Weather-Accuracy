"""
LLM Configuration - Supports Google Gemini and OpenAI
"""

import os
from typing import Optional
from langchain_core.language_models import BaseChatModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def get_llm(provider: Optional[str] = None, temperature: float = 0) -> BaseChatModel:
    """
    Get configured LLM based on provider setting.
    
    Args:
        provider: LLM provider ('gemini', 'openai'). 
                 If None, uses LLM_PROVIDER env var.
        temperature: Model temperature (0-1)
    
    Returns:
        Configured LLM instance
    
    Raises:
        ValueError: If provider is not supported or API key is missing
    """
    provider = provider or os.getenv("LLM_PROVIDER", "gemini").lower()
    
    if provider == "gemini":
        return _get_gemini_llm(temperature)
    elif provider == "openai":
        return _get_openai_llm(temperature)
    else:
        raise ValueError(
            f"Unsupported LLM provider: {provider}. "
            f"Supported: gemini, openai"
        )


def _get_gemini_llm(temperature: float) -> BaseChatModel:
    """
    Get Google Gemini LLM (Free tier: 60 requests/minute).
    
    Gemini is excellent for:
    - Function/tool calling
    - Long context (up to 2M tokens)
    - Free tier is very generous
    """
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError:
        raise ImportError(
            "langchain-google-genai not installed. "
            "Run: pip install langchain-google-genai"
        )
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "your_google_api_key_here":
        raise ValueError(
            "GOOGLE_API_KEY not set.\n"
            "Get one at https://makersuite.google.com/app/apikey (FREE)\n"
            "Then add to backend/.env: GOOGLE_API_KEY=your_key_here"
        )
    
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",  # Stable, fast, and free
        temperature=temperature,
        google_api_key=api_key,
        convert_system_message_to_human=True  # Gemini compatibility
    )


def _get_openai_llm(temperature: float) -> BaseChatModel:
    """Get OpenAI LLM (Paid)."""
    from langchain_openai import ChatOpenAI
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        raise ValueError(
            "OPENAI_API_KEY not set. "
            "Get one at https://platform.openai.com/api-keys"
        )
    
    return ChatOpenAI(
        model="gpt-4",
        temperature=temperature,
        api_key=api_key
    )


def list_available_providers() -> dict:
    """
    Check which LLM providers are available.
    
    Returns:
        Dict with provider availability status
    """
    providers = {}
    
    # Check Gemini
    gemini_key = os.getenv("GOOGLE_API_KEY")
    providers["gemini"] = {
        "available": bool(gemini_key and gemini_key != "your_google_api_key_here"),
        "cost": "Free (60 req/min)",
        "quality": "Excellent",
        "speed": "Very Fast",
        "tool_support": "Excellent",
        "context": "2M tokens"
    }
    
    # Check OpenAI
    openai_key = os.getenv("OPENAI_API_KEY")
    providers["openai"] = {
        "available": bool(openai_key and openai_key != "your_openai_api_key_here"),
        "cost": "Paid (~$0.002/1K tokens)",
        "quality": "Excellent",
        "speed": "Fast",
        "tool_support": "Excellent",
        "context": "128K tokens"
    }
    
    return providers


def get_model_info(provider: Optional[str] = None) -> dict:
    """Get information about the configured model."""
    provider = provider or os.getenv("LLM_PROVIDER", "gemini").lower()
    
    models = {
        "gemini": {
            "name": "Gemini 1.5 Flash",
            "context_window": "2M tokens",
            "strengths": [
                "Excellent tool/function calling",
                "Very long context",
                "Fast inference",
                "Free tier"
            ],
            "best_for": "Tool-heavy applications like ours"
        },
        "openai": {
            "name": "GPT-4",
            "context_window": "128K tokens",
            "strengths": [
                "Highest quality responses",
                "Excellent reasoning",
                "Strong tool support"
            ],
            "best_for": "Production applications"
        }
    }
    
    return models.get(provider, {})


if __name__ == "__main__":
    """Test LLM configuration."""
    print("🤖 LLM Provider Status\n" + "="*60)
    
    providers = list_available_providers()
    for name, info in providers.items():
        status = "" if info["available"] else ""
        print(f"\n{status} {name.upper()}")
        print(f"   Cost: {info['cost']}")
        print(f"   Quality: {info['quality']}")
        print(f"   Speed: {info['speed']}")
        print(f"   Tool Support: {info['tool_support']}")
        print(f"   Context: {info['context']}")
    
    # Try to initialize configured provider
    print("\n" + "="*60)
    provider = os.getenv("LLM_PROVIDER", "gemini")
    print(f"\n Attempting to initialize: {provider.upper()}")
    
    try:
        llm = get_llm()
        print(f" Successfully initialized {provider.upper()} LLM")
        
        # Get model info
        info = get_model_info(provider)
        if info:
            print(f"\n Model: {info['name']}")
            print(f"   Context: {info['context_window']}")
            print(f"   Best for: {info['best_for']}")
            print(f"\n   Strengths:")
            for strength in info['strengths']:
                print(f"   - {strength}")
        
        # Test a simple call
        print(f"\n🧪 Testing LLM with simple query...")
        response = llm.invoke("Say 'Hello! I'm ready to help with weather predictions.'")
        print(f"   Response: {response.content}")
        
    except Exception as e:
        print(f" Failed to initialize: {e}")
        print("\n Setup Instructions:")
        print("   1. Go to https://makersuite.google.com/app/apikey")
        print("   2. Click 'Create API Key'")
        print("   3. Copy the key")
        print("   4. Add to backend/.env:")
        print("      GOOGLE_API_KEY=your_key_here")
        print("      LLM_PROVIDER=gemini")

