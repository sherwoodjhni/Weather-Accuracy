#!/usr/bin/env python3
"""
Generate embeddings for weather patterns using Sentence Transformers.

This script:
1. Loads weather patterns from MongoDB
2. Generates 384-dimensional embeddings using sentence-transformers
3. Updates patterns with their embeddings
4. Prepares data for loading into Chroma

We use the 'all-MiniLM-L6-v2' model which is:
- Fast (generates embeddings quickly)
- Compact (384 dimensions)
- Good quality (trained on semantic similarity)
- Free (no API calls needed)
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict
from pymongo import MongoClient
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import numpy as np

# Load environment
load_dotenv(Path(__file__).parent.parent / "env.master")

# Get MongoDB configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "weather_prediction")

# Embedding model
MODEL_NAME = 'all-MiniLM-L6-v2'
BATCH_SIZE = 32  # Process patterns in batches for efficiency


def load_embedding_model():
    """Load the sentence transformer model."""
    print(f"🤖 Loading embedding model: {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    print(f" Model loaded (embedding dimension: {model.get_sentence_embedding_dimension()})")
    return model


def generate_embeddings_batch(model: SentenceTransformer, descriptions: List[str]) -> np.ndarray:
    """
    Generate embeddings for a batch of pattern descriptions.
    
    Args:
        model: Sentence transformer model
        descriptions: List of text descriptions
    
    Returns:
        Numpy array of embeddings (batch_size x embedding_dim)
    """
    embeddings = model.encode(
        descriptions,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True  # Normalize for cosine similarity
    )
    return embeddings


def process_patterns(patterns_collection, model: SentenceTransformer):
    """
    Process all patterns and generate embeddings.
    
    Args:
        patterns_collection: MongoDB collection with weather patterns
        model: Sentence transformer model
    """
    # Count total patterns
    total_patterns = patterns_collection.count_documents({})
    print(f"\n Total patterns to process: {total_patterns:,}")
    
    # Process in batches
    processed = 0
    batch_patterns = []
    batch_descriptions = []
    
    # Get all patterns
    cursor = patterns_collection.find({})
    
    for pattern in cursor:
        batch_patterns.append(pattern)
        batch_descriptions.append(pattern['description'])
        
        # Process when batch is full
        if len(batch_patterns) >= BATCH_SIZE:
            # Generate embeddings
            embeddings = generate_embeddings_batch(model, batch_descriptions)
            
            # Update patterns in database
            for i, pat in enumerate(batch_patterns):
                # Convert numpy array to list for MongoDB
                embedding_list = embeddings[i].tolist()
                
                patterns_collection.update_one(
                    {"pattern_id": pat['pattern_id']},
                    {"$set": {
                        "embedding": embedding_list,
                        "embedding_model": MODEL_NAME,
                        "embedding_dimension": len(embedding_list),
                        "embedding_generated_at": datetime.now()
                    }}
                )
            
            processed += len(batch_patterns)
            print(f"  Progress: {processed:,} / {total_patterns:,} patterns ({processed/total_patterns*100:.1f}%)")
            
            # Clear batch
            batch_patterns = []
            batch_descriptions = []
    
    # Process remaining patterns
    if batch_patterns:
        embeddings = generate_embeddings_batch(model, batch_descriptions)
        
        for i, pat in enumerate(batch_patterns):
            embedding_list = embeddings[i].tolist()
            
            patterns_collection.update_one(
                {"pattern_id": pat['pattern_id']},
                {"$set": {
                    "embedding": embedding_list,
                    "embedding_model": MODEL_NAME,
                    "embedding_dimension": len(embedding_list),
                    "embedding_generated_at": datetime.now()
                }}
            )
        
        processed += len(batch_patterns)
        print(f"  Progress: {processed:,} / {total_patterns:,} patterns (100.0%)")
    
    return processed


def verify_embeddings(patterns_collection):
    """Verify that embeddings were generated correctly."""
    print("\n Verifying embeddings...")
    
    # Count patterns with embeddings
    with_embeddings = patterns_collection.count_documents({"embedding": {"$exists": True}})
    total = patterns_collection.count_documents({})
    
    print(f"  Patterns with embeddings: {with_embeddings:,} / {total:,}")
    
    if with_embeddings < total:
        print(f"    Missing embeddings for {total - with_embeddings} patterns")
        return False
    
    # Check embedding dimensions
    sample = patterns_collection.find_one({"embedding": {"$exists": True}})
    if sample:
        embedding_dim = len(sample['embedding'])
        print(f"  ✓ Embedding dimension: {embedding_dim}")
        
        # Check a few embeddings for validity
        print(f"  ✓ Sample embedding range: [{min(sample['embedding']):.3f}, {max(sample['embedding']):.3f}]")
        
        # Calculate norm (should be ~1.0 since we normalized)
        norm = np.linalg.norm(sample['embedding'])
        print(f"  ✓ Sample embedding norm: {norm:.3f} (should be ~1.0)")
    
    print(" Embeddings verified")
    return True


def show_sample_embeddings(patterns_collection, num_samples=3):
    """Show sample patterns and their embeddings."""
    print(f"\n Sample Patterns with Embeddings:")
    
    samples = list(patterns_collection.find({"embedding": {"$exists": True}}).limit(num_samples))
    
    for i, sample in enumerate(samples, 1):
        print(f"\n  Sample {i}:")
        print(f"    Pattern ID: {sample['pattern_id']}")
        print(f"    Location: {sample['location_name']}")
        print(f"    Date: {sample['start_date']} to {sample['end_date']}")
        print(f"    Season: {sample['season']}")
        print(f"    Temp: {sample['temp_mean']:.1f}°C ({sample['temp_trend']})")
        print(f"    Pressure: {sample['pressure_mean']:.1f} hPa ({sample['pressure_trend']})")
        print(f"    Condition: {sample['dominant_condition']}")
        print(f"    Embedding: [{sample['embedding'][0]:.3f}, {sample['embedding'][1]:.3f}, ..., {sample['embedding'][-1]:.3f}]")
        print(f"    Embedding dimension: {len(sample['embedding'])}")


def calculate_similarity_example(patterns_collection):
    """Calculate similarity between two random patterns as an example."""
    print("\n🔬 Similarity Calculation Example:")
    
    # Get two random patterns
    patterns = list(patterns_collection.aggregate([{"$sample": {"size": 2}}]))
    
    if len(patterns) < 2:
        print("  Not enough patterns for comparison")
        return
    
    pattern1 = patterns[0]
    pattern2 = patterns[1]
    
    # Calculate cosine similarity
    emb1 = np.array(pattern1['embedding'])
    emb2 = np.array(pattern2['embedding'])
    
    # Cosine similarity (dot product of normalized vectors)
    similarity = np.dot(emb1, emb2)
    
    print(f"\n  Pattern 1:")
    print(f"    {pattern1['location_name']}, {pattern1['start_date']}")
    print(f"    {pattern1['temp_mean']:.1f}°C, {pattern1['dominant_condition']}")
    
    print(f"\n  Pattern 2:")
    print(f"    {pattern2['location_name']}, {pattern2['start_date']}")
    print(f"    {pattern2['temp_mean']:.1f}°C, {pattern2['dominant_condition']}")
    
    print(f"\n  Cosine Similarity: {similarity:.4f}")
    
    if similarity > 0.8:
        print("  → Very similar patterns!")
    elif similarity > 0.6:
        print("  → Similar patterns")
    elif similarity > 0.4:
        print("  → Somewhat similar")
    else:
        print("  → Different patterns")


def main():
    """Main execution."""
    print("=" * 70)
    print(" Generating Weather Pattern Embeddings")
    print("=" * 70)
    
    # Connect to MongoDB
    print(f"\n🔌 Connecting to MongoDB at {MONGODB_URL}...")
    client = MongoClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    patterns_collection = db['weather_patterns']
    
    # Check connection
    try:
        client.admin.command('ping')
        print(" MongoDB connected")
    except Exception as e:
        print(f" MongoDB connection failed: {e}")
        sys.exit(1)
    
    # Load embedding model
    model = load_embedding_model()
    
    # Generate embeddings
    print(f"\n{'='*70}")
    print(" Generating Embeddings")
    print('='*70)
    print(f"Batch size: {BATCH_SIZE}")
    
    start_time = datetime.now()
    processed = process_patterns(patterns_collection, model)
    end_time = datetime.now()
    
    duration = (end_time - start_time).total_seconds()
    rate = processed / duration if duration > 0 else 0
    
    print(f"\n⏱  Processing time: {duration:.1f} seconds")
    print(f"📈 Processing rate: {rate:.1f} patterns/second")
    
    # Verify embeddings
    print(f"\n{'='*70}")
    verify_embeddings(patterns_collection)
    
    # Show samples
    show_sample_embeddings(patterns_collection)
    
    # Calculate similarity example
    calculate_similarity_example(patterns_collection)
    
    # Summary
    print(f"\n{'='*70}")
    print(" Summary")
    print('='*70)
    
    total = patterns_collection.count_documents({})
    with_embeddings = patterns_collection.count_documents({"embedding": {"$exists": True}})
    
    print(f"Total patterns: {total:,}")
    print(f"Patterns with embeddings: {with_embeddings:,}")
    print(f"Success rate: {with_embeddings/total*100:.1f}%")
    
    # Calculate storage size
    sample = patterns_collection.find_one({"embedding": {"$exists": True}})
    if sample:
        # Each float is ~8 bytes, plus overhead
        embedding_size_bytes = len(sample['embedding']) * 8
        total_embedding_size_mb = (embedding_size_bytes * with_embeddings) / (1024 * 1024)
        print(f"Estimated embedding storage: {total_embedding_size_mb:.2f} MB")
    
    print("\n Embedding generation complete!")
    print("="*70)
    print("\n📌 Next step: Load embeddings to Chroma")
    print("   Run: python scripts/load_to_chroma.py")
    
    client.close()


if __name__ == "__main__":
    main()

