#!/usr/bin/env python3
"""
Test all three agent tools together.

This script demonstrates the complete workflow:
1. Get current weather
2. Search for similar patterns
3. Calculate forecast accuracy
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from backend.tools import get_current_weather, search_similar_patterns, calculate_accuracy


def test_tool_workflow():
    """Test the complete tool workflow."""
    print("=" * 70)
    print("🧪 Testing Agent Tools Workflow")
    print("=" * 70)
    
    # Test 1: Get current weather
    print("\n" + "="*70)
    print("TOOL 1: get_current_weather")
    print("="*70)
    
    print("\n📍 Fetching current weather for New York...")
    current_weather = get_current_weather.invoke({"location": "new_york"})
    
    if "error" in current_weather:
        print(f" Error: {current_weather['error']}")
        return False
    
    print(f" Weather data retrieved")
    print(f"   Location: {current_weather['location']}")
    print(f"   Temperature: {current_weather['current']['temperature']:.1f}°C")
    print(f"   Condition: {current_weather['current']['condition']}")
    print(f"   Pressure: {current_weather['current']['pressure']:.1f} hPa")
    print(f"   Humidity: {current_weather['current']['humidity']:.0f}%")
    print(f"   Season: {current_weather['current']['season']}")
    print(f"   Trends: Temp {current_weather['recent_trend']['temp_trend']}, "
          f"Pressure {current_weather['recent_trend']['pressure_trend']}")
    
    # Test 2: Search similar patterns
    print("\n" + "="*70)
    print("TOOL 2: search_similar_patterns")
    print("="*70)
    
    print("\n Searching for similar historical patterns...")
    similar_patterns = search_similar_patterns.invoke({
        "current_weather": current_weather,
        "n_results": 20,
        "location_filter": current_weather['location']
    })
    
    if "error" in similar_patterns:
        print(f" Error: {similar_patterns['error']}")
        return False
    
    print(f" Found {similar_patterns['count']} similar patterns")
    print(f"   Average similarity: {similar_patterns['statistics']['average_similarity']:.3f}")
    print(f"   Similarity level: {similar_patterns['statistics']['similarity_level']}")
    
    print(f"\n   Top 5 most similar patterns:")
    for i, pattern in enumerate(similar_patterns['patterns'][:5], 1):
        print(f"\n   {i}. {pattern['date_range']['start']} (Similarity: {pattern['similarity']:.3f})")
        print(f"      Temp: {pattern['temperature']['mean']:.1f}°C ({pattern['temperature']['trend']})")
        print(f"      Pressure: {pattern['pressure']['mean']:.1f} hPa ({pattern['pressure']['trend']})")
        print(f"      Condition: {pattern['condition']}, Precip: {pattern['precipitation']['total']:.1f}mm")
    
    # Test 3: Calculate accuracy
    print("\n" + "="*70)
    print("TOOL 3: calculate_accuracy")
    print("="*70)
    
    print("\n Calculating forecast accuracy prediction...")
    
    # Use first day of forecast for prediction
    forecast_day = current_weather['forecast_daily'][0] if current_weather['forecast_daily'] else {}
    
    accuracy_result = calculate_accuracy.invoke({
        "similar_patterns": similar_patterns,
        "forecast_data": forecast_day
    })
    
    if "error" in accuracy_result:
        print(f" Error: {accuracy_result['error']}")
        return False
    
    print(f" Accuracy prediction calculated")
    print(f"\n   Predicted Accuracy: {accuracy_result['predicted_accuracy']*100:.1f}%")
    print(f"   Confidence: {accuracy_result['confidence']*100:.1f}%")
    print(f"   Accuracy Level: {accuracy_result['accuracy_level']}")
    print(f"   Confidence Level: {accuracy_result['confidence_level']}")
    print(f"\n   Recommendation:")
    print(f"   {accuracy_result['recommendation']}")
    
    print(f"\n   Full Explanation:")
    print("   " + "\n   ".join(accuracy_result['explanation'].split("\n")))
    
    # Summary
    print("\n" + "="*70)
    print(" WORKFLOW SUMMARY")
    print("="*70)
    print(f" All 3 tools executed successfully")
    print(f" Current weather: {current_weather['current']['temperature']:.1f}°C, {current_weather['current']['condition']}")
    print(f" Similar patterns found: {similar_patterns['count']}")
    print(f" Forecast accuracy: {accuracy_result['predicted_accuracy']*100:.1f}% (confidence: {accuracy_result['confidence']*100:.1f}%)")
    
    return True


def test_both_cities():
    """Test with both cities."""
    print("\n\n" + "="*70)
    print("🌍 Testing Both Cities")
    print("="*70)
    
    cities = ["new_york", "los_angeles"]
    results = {}
    
    for city in cities:
        print(f"\n{'='*70}")
        print(f"Testing: {city.replace('_', ' ').title()}")
        print('='*70)
        
        # Get weather
        weather = get_current_weather.invoke({"location": city})
        if "error" in weather:
            print(f" Failed to get weather")
            continue
        
        # Search patterns
        patterns = search_similar_patterns.invoke({
            "current_weather": weather,
            "n_results": 15
        })
        if "error" in patterns:
            print(f" Failed to search patterns")
            continue
        
        # Calculate accuracy
        forecast = weather['forecast_daily'][0] if weather['forecast_daily'] else {}
        accuracy = calculate_accuracy.invoke({
            "similar_patterns": patterns,
            "forecast_data": forecast
        })
        if "error" in accuracy:
            print(f" Failed to calculate accuracy")
            continue
        
        print(f" {weather['location']}")
        print(f"   Current: {weather['current']['temperature']:.1f}°C, {weather['current']['condition']}")
        print(f"   Patterns: {patterns['count']} found (avg similarity: {patterns['statistics']['average_similarity']:.3f})")
        print(f"   Accuracy: {accuracy['predicted_accuracy']*100:.1f}% (confidence: {accuracy['confidence']*100:.1f}%)")
        
        results[city] = {
            "weather": weather,
            "patterns": patterns,
            "accuracy": accuracy
        }
    
    return results


def main():
    """Main execution."""
    print("\n" + "="*70)
    print(" Agent Tools Test Suite")
    print("="*70)
    
    # Test complete workflow
    success = test_tool_workflow()
    
    if not success:
        print("\n Workflow test failed")
        return 1
    
    # Test both cities
    test_both_cities()
    
    print("\n\n" + "="*70)
    print(" ALL TESTS PASSED")
    print("="*70)
    print("\n📌 Next steps:")
    print("   1. Create LangGraph agent workflow")
    print("   2. Add conversational interface")
    print("   3. Connect to frontend")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

