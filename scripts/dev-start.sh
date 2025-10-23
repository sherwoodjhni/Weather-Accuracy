#!/bin/bash
# Start all development services

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# Create logs directory
mkdir -p logs

echo "Starting Weather Prediction Agent"
echo "====================================="
echo ""

# Start MongoDB
echo "Starting MongoDB..."
bash scripts/start_mongodb.sh
echo ""

# Start Backend
echo "Starting Backend (FastAPI)..."
cd "$PROJECT_ROOT"
source venv/bin/activate
nohup python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload > logs/backend.log 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID > logs/backend.pid
echo "   Backend started (PID: $BACKEND_PID)"
echo "   Logs: tail -f logs/backend.log"
echo ""

# Wait for backend to start
echo "Waiting for backend to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
        echo "   Backend is ready!"
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "   Backend took longer than expected to start"
    fi
done
echo ""

# Start Frontend
echo "Starting Frontend (Next.js)..."
cd "$PROJECT_ROOT/frontend"
nohup npm run dev > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
echo $FRONTEND_PID > ../logs/frontend.pid
echo "   Frontend started (PID: $FRONTEND_PID)"
echo "   Logs: tail -f logs/frontend.log"
echo ""

# Wait for frontend to start
echo "Waiting for frontend to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:3000 > /dev/null 2>&1; then
        echo "   Frontend is ready!"
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "   Frontend took longer than expected to start"
    fi
done
echo ""

echo "All services started!"
echo "====================================="
echo ""
echo "Access points:"
echo "   Frontend:  http://localhost:3000"
echo "   Backend:   http://localhost:8000"
echo "   API Docs:  http://localhost:8000/docs"
echo "   MongoDB:   mongodb://localhost:27017"
echo ""
echo "Useful commands:"
echo "   make status        - Check service status"
echo "   make health        - Run health checks"
echo "   make logs          - View all logs"
echo "   make logs-backend  - View backend logs"
echo "   make logs-frontend - View frontend logs"
echo "   make stop          - Stop all services"
echo ""
echo "Tip: Run 'make help' to see all available commands"
echo ""

