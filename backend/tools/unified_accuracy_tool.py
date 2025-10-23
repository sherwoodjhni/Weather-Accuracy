"""
Unified tool for forecast accuracy prediction.
Combines weather fetching, pattern matching, and accuracy calculation in one tool.
"""

from typing import Dict, Any
import logging
from langchain.tools import tool

from backend.tools.weather_tools import CITIES, get_weather_condition
from backend.tools.pattern_tools import get_chroma_client
import requests
import statistics

# Set up logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def calculate_confidence(
    num_patterns: int,
    avg_similarity: float,
    accuracy_variance: float
) -> float:
    """
    Calculate confidence in the accuracy prediction.
    
    High confidence when:
    - Many high-quality patterns found (quality × quantity)
    - Patterns are very similar
    - Accuracies are consistent (low variance)
    
    Args:
        num_patterns: Number of similar patterns found
        avg_similarity: Average similarity score
        accuracy_variance: Variance in accuracy scores
    
    Returns:
        Confidence score between 0 and 1
    """
    # Factor 1: Quality-weighted pattern count (quality × quantity)
    # This rewards both having many patterns AND them being high quality
    quality_weighted_count = (num_patterns * avg_similarity) / 30
    pattern_score = min(1.0, quality_weighted_count)
    
    # Factor 2: Average similarity (higher = better)
    # Boost this since it's the most direct measure of pattern quality
    similarity_score = avg_similarity
    
    # Factor 3: Consistency (low variance = better)
    consistency_score = max(0, 1 - (accuracy_variance * 5))
    
    # Combine factors with adjusted weights (similarity is now most important)
    confidence = (
        pattern_score * 0.25 +      # Quality-weighted count
        similarity_score * 0.50 +    # Direct similarity (increased weight)
        consistency_score * 0.25     # Consistency
    )
    
    return min(1.0, max(0.0, confidence))


def generate_explanation(
    predicted_accuracy: float,
    confidence: float,
    num_patterns: int,
    avg_similarity: float,
    forecast_summary: Dict[str, Any]
) -> str:
    """
    Generate human-readable explanation of the accuracy prediction.
    
    Args:
        predicted_accuracy: Predicted accuracy (0-1)
        confidence: Confidence level (0-1)
        num_patterns: Number of patterns analyzed
        avg_similarity: Average similarity score
        forecast_summary: Summary of forecast data
    
    Returns:
        Human-readable explanation string
    """
    # Accuracy level description
    if predicted_accuracy >= 0.8:
        accuracy_desc = "very high"
        reliability = "very reliable"
    elif predicted_accuracy >= 0.7:
        accuracy_desc = "high"
        reliability = "quite reliable"
    elif predicted_accuracy >= 0.6:
        accuracy_desc = "moderate"
        reliability = "moderately reliable"
    else:
        accuracy_desc = "low"
        reliability = "less reliable"
    
    # Confidence description
    if confidence >= 0.8:
        confidence_desc = "very high confidence"
    elif confidence >= 0.65:
        confidence_desc = "high confidence"
    elif confidence >= 0.5:
        confidence_desc = "moderate confidence"
    else:
        confidence_desc = "lower confidence"
    
    # Build explanation
    explanation = (
        f"Based on {num_patterns} similar weather patterns from historical data, "
        f"the forecast is predicted to be {reliability} with {accuracy_desc} accuracy "
        f"({int(predicted_accuracy * 100)}%). This prediction has {confidence_desc} "
        f"({int(confidence * 100)}%) based on the similarity of current conditions "
        f"to past patterns (average similarity: {int(avg_similarity * 100)}%)."
    )
    
    return explanation


@tool
def predict_forecast_accuracy(location: str) -> Dict[str, Any]:
    """
    Predict how accurate the weather forecast will be for a location.
    
    This tool automatically:
    1. Fetches current weather conditions
    2. Searches for similar historical weather patterns
    3. Calculates predicted forecast accuracy based on historical data
    4. Provides confidence level and detailed explanation
    
    Args:
        location: City name (e.g., "Los Angeles", "New York", "los_angeles", "new_york")
    
    Returns:
        Dictionary with:
        - predicted_accuracy: Float between 0-1 (e.g., 0.78 = 78% accurate)
        - confidence: Float between 0-1 indicating confidence in prediction
        - explanation: Human-readable explanation
        - current_conditions: Current weather data used for analysis
        - patterns_analyzed: Number of similar historical patterns found
    
    Example:
        result = predict_forecast_accuracy("New York")
        # Returns: {"predicted_accuracy": 0.78, "confidence": 0.85, "explanation": "...", ...}
    """
    logger.info(f"predict_forecast_accuracy called:")
    logger.info(f"   Location: {location}")
    
    try:
        # Step 1: Normalize location
        location_key = location.lower().split(',')[0].strip().replace(" ", "_")
        
        if location_key not in CITIES:
            logger.warning(f"   Unknown location: {location}")
            return {
                "error": f"Unknown location: {location}. Available: {', '.join(CITIES.keys())}",
                "available_cities": list(CITIES.keys())
            }
        
        coords = CITIES[location_key]
        logger.info(f"   Coordinates: {coords}")
        
        # Get the full location name for Chroma filter (e.g., "Los Angeles, CA")
        location_full_name = coords["name"]
        logger.info(f"   Full location name for Chroma: {location_full_name}")
        
        # Step 2: Fetch current weather
        logger.info(f"   📡 Fetching current weather from Open-Meteo...")
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": coords["latitude"],
            "longitude": coords["longitude"],
            "current": ["temperature_2m", "relative_humidity_2m", "weather_code", 
                       "surface_pressure", "wind_speed_10m"],
            "hourly": ["temperature_2m", "weather_code"],
            "daily": ["weather_code", "temperature_2m_max", "temperature_2m_min"],
            "timezone": coords.get("timezone", "auto"),  # Use city's timezone
            "forecast_days": 7
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        current = data["current"]
        current_temp = current["temperature_2m"]
        current_humidity = current["relative_humidity_2m"]
        current_pressure = current["surface_pressure"]
        current_wind_speed = current["wind_speed_10m"]
        current_condition = "clear" if current["weather_code"] < 3 else "cloudy"
        
        logger.info(f"   Current weather: {current_temp}°C, {current_condition}, {current_humidity}% humidity")
        
        # Prepare current weather data for frontend display (same format as get_current_weather tool)
        current_weather_display = {
            "location": location_full_name,
            "current": {
                "temperature": current_temp,
                "condition": current_condition,
                "humidity": current_humidity,
                "wind_speed": current_wind_speed,
                "pressure": current_pressure
            }
        }
        
        # Prepare weekly forecast data for frontend display (same format as get_week_forecast tool)
        daily_forecast = []
        for i in range(7):
            daily_forecast.append({
                "date": data["daily"]["time"][i],
                "temp_max": data["daily"]["temperature_2m_max"][i],
                "temp_min": data["daily"]["temperature_2m_min"][i],
                "dominant_condition": "clear" if data["daily"]["weather_code"][i] < 3 else "cloudy"
            })
        
        weekly_forecast_display = {
            "location": location_full_name,
            "daily_forecast": daily_forecast
        }
        
        # Step 3: Search for similar patterns in Chroma
        logger.info(f"   Searching for similar historical patterns...")
        
        chroma_client = get_chroma_client()
        collection = chroma_client.get_collection(name="weather_patterns")
        
        # Create a more detailed query that emphasizes actual temperature values
        query_text = f"""Weather pattern in {location_full_name}.
Temperature around {current_temp:.1f}°C with average near {current_temp:.1f}°C.
Pressure around {current_pressure:.1f} hPa with average near {current_pressure:.1f} hPa.
Humidity average {current_humidity:.1f}%.
Condition: {current_condition}.
"""
        
        # Filter by location AND temperature range (±1°C from current temp)
        # This ensures we find patterns with very similar actual temperatures
        temp_min = current_temp - 1.0
        temp_max = current_temp + 1.0
        
        where_filter = {
            "$and": [
                {"location_name": location_full_name},
                {"temp_mean": {"$gte": temp_min}},
                {"temp_mean": {"$lte": temp_max}}
            ]
        }
        
        logger.info(f"   Query: Temperature {current_temp:.1f}°C, filtering for {temp_min:.1f}°C to {temp_max:.1f}°C")
        
        # Query Chroma for a larger set, then filter by similarity threshold
        # Request more results initially (we'll filter by quality)
        results = collection.query(
            query_texts=[query_text],
            n_results=100,  # Query more patterns within temp range
            where=where_filter,
            include=["metadatas", "documents", "distances"]
        )
        
        if not results or not results.get("ids") or not results["ids"][0]:
            logger.warning(f"   No similar patterns found")
            return {
                "error": "No similar historical patterns found for this location",
                "location": location,
                "current_conditions": {
                    "temperature": current_temp,
                    "humidity": current_humidity,
                    "pressure": current_pressure,
                    "condition": current_condition
                }
            }
        
        # Filter by similarity threshold (only keep high-quality matches)
        SIMILARITY_THRESHOLD = 0.75  # Only patterns with >75% similarity
        MIN_PATTERNS = 5  # Require at least this many patterns
        
        all_distances = results["distances"][0]
        all_similarities = [1 - d for d in all_distances]
        
        # Find indices of high-similarity patterns
        high_quality_indices = [i for i, sim in enumerate(all_similarities) if sim >= SIMILARITY_THRESHOLD]
        
        if len(high_quality_indices) < MIN_PATTERNS:
            logger.warning(f"   Only {len(high_quality_indices)} patterns above {SIMILARITY_THRESHOLD} threshold")
            logger.info(f"   Lowering threshold to include at least {MIN_PATTERNS} patterns...")
            # Use top N patterns regardless of threshold
            high_quality_indices = list(range(min(MIN_PATTERNS, len(all_similarities))))
        
        # Filter results to only high-quality patterns
        filtered_ids = [results["ids"][0][i] for i in high_quality_indices]
        filtered_metadatas = [results["metadatas"][0][i] for i in high_quality_indices]
        filtered_distances = [all_distances[i] for i in high_quality_indices]
        filtered_similarities = [all_similarities[i] for i in high_quality_indices]
        
        # Update results with filtered data
        results["ids"] = [filtered_ids]
        results["metadatas"] = [filtered_metadatas]
        results["distances"] = [filtered_distances]
        
        num_patterns = len(filtered_ids)
        distances = filtered_distances
        similarities = filtered_similarities
        avg_similarity = sum(similarities) / len(similarities)
        
        logger.info(f"   Found {num_patterns} high-quality patterns (similarity ≥ {SIMILARITY_THRESHOLD:.2f})")
        logger.info(f"   Similarity range: {min(similarities):.3f} to {max(similarities):.3f} (avg: {avg_similarity:.3f})")
        logger.info(f"   Processing {len(results.get('metadatas', [[]])[0])} metadata records")
        
        # Step 4: Calculate accuracy based on patterns
        logger.info(f"   Calculating forecast accuracy...")
        
        # Simulate accuracy for each pattern based on characteristics
        accuracies = []
        metadatas = results.get("metadatas", [[]])[0]
        
        for i, metadata in enumerate(metadatas):
            # Base accuracy
            base_accuracy = 0.75
            
            # Adjust for stability (condition changes)
            condition_changes = int(metadata.get("condition_changes", 2))
            if condition_changes >= 3:
                base_accuracy -= 0.10  # Unstable weather
            elif condition_changes <= 1:
                base_accuracy += 0.10  # Stable weather
            
            # Adjust for pressure changes
            pressure_change = abs(float(metadata.get("pressure_change", 0)))
            if pressure_change > 10:
                base_accuracy -= 0.15
            elif pressure_change < 3:
                base_accuracy += 0.05
            
            # Adjust for precipitation
            precip = float(metadata.get("precip_total", 0))
            if precip > 20:
                base_accuracy -= 0.10
            elif precip < 2:
                base_accuracy += 0.05
            
            # Adjust for temperature range
            temp_change = abs(float(metadata.get("temp_change", 0)))
            if temp_change > 10:
                base_accuracy -= 0.08
            
            # Ensure between 0.3 and 1.0
            accuracy = min(1.0, max(0.3, base_accuracy))
            accuracies.append(accuracy)
        
        logger.info(f"   Calculated {len(accuracies)} accuracy scores")
        logger.info(f"   Accuracy range: {min(accuracies):.3f} to {max(accuracies):.3f} (mean: {statistics.mean(accuracies):.3f})")
        
        # Calculate weighted accuracy (emphasize more similar patterns)
        weighted_accuracies = []
        total_weight = 0
        
        for i, (similarity, accuracy) in enumerate(zip(similarities, accuracies)):
            weight = similarity ** 2
            weighted_accuracies.append(accuracy * weight)
            total_weight += weight
        
        if total_weight > 0:
            predicted_accuracy = sum(weighted_accuracies) / total_weight
        else:
            predicted_accuracy = statistics.mean(accuracies)
        
        logger.info(f"   Weighted predicted accuracy: {predicted_accuracy:.3f} ({predicted_accuracy*100:.1f}%)")
        
        # Calculate confidence
        accuracy_variance = statistics.variance(accuracies) if len(accuracies) > 1 else 0.1
        confidence = calculate_confidence(
            num_patterns=num_patterns,
            avg_similarity=avg_similarity,
            accuracy_variance=accuracy_variance
        )
        
        logger.info(f"   🎲 Confidence level: {confidence:.3f} ({confidence*100:.1f}%)")
        logger.info(f"   📈 Accuracy variance: {accuracy_variance:.4f}")
        
        # Generate explanation
        explanation = generate_explanation(
            predicted_accuracy=predicted_accuracy,
            confidence=confidence,
            num_patterns=num_patterns,
            avg_similarity=avg_similarity,
            forecast_summary={}
        )
        
        logger.info(f"   Prediction complete!")
        logger.info(f"   FINAL RESULTS:")
        logger.info(f"      • Predicted Accuracy: {predicted_accuracy:.1%}")
        logger.info(f"      • Confidence: {confidence:.1%}")
        logger.info(f"      • Patterns Analyzed: {num_patterns}")
        logger.info(f"      • Accuracy Level: {'high' if predicted_accuracy >= 0.8 else 'medium' if predicted_accuracy >= 0.6 else 'low'}")
        logger.info(f"      • Confidence Level: {'high' if confidence >= 0.75 else 'medium' if confidence >= 0.5 else 'low'}")
        
        result = {
            "predicted_accuracy": round(predicted_accuracy, 3),
            "confidence": round(confidence, 3),
            "accuracy_percentage": f"{round(predicted_accuracy * 100)}%",
            "confidence_percentage": f"{round(confidence * 100)}%",
            "explanation": explanation,
            "current_conditions": {
                "location": location,
                "temperature": current_temp,
                "humidity": current_humidity,
                "pressure": current_pressure,
                "condition": current_condition
            },
            "patterns_analyzed": num_patterns,
            "average_similarity": round(avg_similarity, 3),
            "accuracy_level": "high" if predicted_accuracy >= 0.8 else "medium" if predicted_accuracy >= 0.6 else "low",
            "confidence_level": "high" if confidence >= 0.75 else "medium" if confidence >= 0.5 else "low",
            # Add display data for frontend (agent doesn't see this, only frontend uses it)
            "current_weather_display": current_weather_display,
            "weekly_forecast_display": weekly_forecast_display
        }
        
        return result
        
    except Exception as e:
        logger.error(f"   ERROR in predict_forecast_accuracy!")
        logger.error(f"   Error type: {type(e).__name__}")
        logger.error(f"   Error message: {str(e)}")
        import traceback
        logger.error(f"   Full traceback:")
        for line in traceback.format_exc().split('\n'):
            if line.strip():
                logger.error(f"      {line}")
        return {
            "error": f"Failed to predict accuracy: {str(e)}",
            "location": location
        }

