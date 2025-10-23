#!/bin/bash
# Start MongoDB if it's not already running

MONGODB_BIN="$HOME/mongodb/mongodb-macos-aarch64--8.2.1/bin/mongod"
MONGODB_DATA="$HOME/mongodb/data/db"
MONGODB_LOG="$HOME/mongodb/log/mongod.log"

# Check if MongoDB is already running
if pgrep -x "mongod" > /dev/null; then
    echo "MongoDB is already running"
    exit 0
fi

# Check if MongoDB binary exists
if [ ! -f "$MONGODB_BIN" ]; then
    echo "MongoDB binary not found at $MONGODB_BIN"
    echo "   Please install MongoDB first"
    exit 1
fi

# Create data and log directories if they don't exist
mkdir -p "$MONGODB_DATA"
mkdir -p "$(dirname "$MONGODB_LOG")"

# Start MongoDB in the background
echo "Starting MongoDB..."
"$MONGODB_BIN" --dbpath "$MONGODB_DATA" --logpath "$MONGODB_LOG" &

# Wait a moment for MongoDB to start
sleep 2

# Check if MongoDB started successfully
if pgrep -x "mongod" > /dev/null; then
    echo "MongoDB started successfully"
    echo "   Data directory: $MONGODB_DATA"
    echo "   Log file: $MONGODB_LOG"
    echo "   Connection: mongodb://localhost:27017/"
else
    echo "Failed to start MongoDB"
    echo "   Check the log file: $MONGODB_LOG"
    exit 1
fi

