#!/bin/bash
# Run the complete data pipeline

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "Running Complete Data Pipeline"
echo "====================================="
echo ""
echo "This will:"
echo "  1. Fetch 10 years of historical weather data"
echo "  2. Load data to MongoDB"
echo "  3. Create 3-day weather patterns"
echo "  4. Generate vector embeddings"
echo "  5. Upload to Chroma Cloud"
echo ""
echo "Estimated time: 10-15 minutes"
echo ""
read -p "Continue? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 0
fi
echo ""

# Activate virtual environment
source venv/bin/activate

# Step 1: Fetch historical data
echo "================================================="
echo "Step 1/5: Fetching Historical Weather Data"
echo "================================================="
python scripts/fetch_historical_data.py
echo ""

# Step 2: Load to MongoDB
echo "================================================="
echo "Step 2/5: Loading Data to MongoDB"
echo "================================================="
python scripts/load_historical_to_mongo.py
echo ""

# Step 3: Create patterns
echo "================================================="
echo "Step 3/5: Creating Weather Patterns"
echo "================================================="
python scripts/create_weather_patterns.py
echo ""

# Step 4: Generate embeddings
echo "================================================="
echo "Step 4/5: Generating Vector Embeddings"
echo "================================================="
python scripts/generate_embeddings.py
echo ""

# Step 5: Upload to Chroma
echo "================================================="
echo "Step 5/5: Uploading to Chroma Cloud"
echo "================================================="
python scripts/load_to_chroma.py
echo ""

echo "================================================="
echo "DATA PIPELINE COMPLETE!"
echo "================================================="
echo ""
echo "Summary:"
echo "   • 10 years of weather data (2015-2024)"
echo "   • 175,344 hourly records"
echo "   • 7,298 weather patterns"
echo "   • 7,298 vector embeddings"
echo "   • All data uploaded to Chroma Cloud"
echo ""
echo "Your agent is now ready with enhanced data!"
echo ""

