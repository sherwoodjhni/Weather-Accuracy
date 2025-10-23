#!/bin/bash
# Stop all development services

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "Stopping Weather Prediction Agent"
echo "====================================="
echo ""

# Stop Backend
if [ -f logs/backend.pid ]; then
    BACKEND_PID=$(cat logs/backend.pid)
    if kill -0 $BACKEND_PID 2>/dev/null; then
        echo "Stopping Backend (PID: $BACKEND_PID)..."
        kill $BACKEND_PID 2>/dev/null || true
        sleep 1
        # Force kill if still running
        kill -9 $BACKEND_PID 2>/dev/null || true
        echo "   Backend stopped"
    else
        echo "Backend not running"
    fi
    rm -f logs/backend.pid
else
    echo "Backend: No PID file found"
    # Try to kill by port
    if lsof -ti:8000 > /dev/null 2>&1; then
        echo "   Killing process on port 8000..."
        kill -9 $(lsof -ti:8000) 2>/dev/null || true
        echo "   Stopped process on port 8000"
    fi
fi
echo ""

# Stop Frontend
if [ -f logs/frontend.pid ]; then
    FRONTEND_PID=$(cat logs/frontend.pid)
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        echo "Stopping Frontend (PID: $FRONTEND_PID)..."
        kill $FRONTEND_PID 2>/dev/null || true
        sleep 1
        # Force kill if still running
        kill -9 $FRONTEND_PID 2>/dev/null || true
        echo "   Frontend stopped"
    else
        echo "Frontend not running"
    fi
    rm -f logs/frontend.pid
else
    echo "Frontend: No PID file found"
    # Try to kill by port
    if lsof -ti:3000 > /dev/null 2>&1; then
        echo "   Killing process on port 3000..."
        kill -9 $(lsof -ti:3000) 2>/dev/null || true
        echo "   Stopped process on port 3000"
    fi
fi
echo ""

# Also kill any uvicorn or next processes
echo "Cleaning up any remaining processes..."
pkill -f "uvicorn backend.main:app" 2>/dev/null || true
pkill -f "next dev" 2>/dev/null || true
echo "   Cleanup complete"
echo ""

# MongoDB (optional - user might want to keep it running)
echo "Note: MongoDB is still running"
echo "   To stop MongoDB: brew services stop mongodb-community"
echo ""

echo "All services stopped!"
echo ""

