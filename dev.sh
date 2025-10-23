#!/bin/bash
# Development startup script - starts MongoDB, backend, and frontend

set -e  # Exit on error

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "Starting Weather Prediction Agent Development Environment"
echo "============================================================"

# Start MongoDB
echo ""
echo "Starting MongoDB..."
bash scripts/start_mongodb.sh

# Check if we should start the backend
if [ "$1" == "--backend" ] || [ "$1" == "--all" ]; then
    echo ""
    echo "Starting Backend (FastAPI)..."
    cd backend
    source ../venv/bin/activate
    uvicorn main:app --reload &
    BACKEND_PID=$!
    echo "   Backend PID: $BACKEND_PID"
    cd ..
fi

# Start frontend
echo ""
echo "Starting Frontend (Next.js)..."
cd frontend

if [ "$1" == "--all" ]; then
    npm run dev
else
    npm run dev &
    FRONTEND_PID=$!
    echo "   Frontend PID: $FRONTEND_PID"
fi

# If running all services, wait for Ctrl+C
if [ "$1" == "--all" ]; then
    echo ""
    echo "All services started!"
    echo "   Frontend: http://localhost:3000"
    echo "   Backend:  http://localhost:8000"
    echo "   MongoDB:  mongodb://localhost:27017/"
    echo ""
    echo "Press Ctrl+C to stop all services"
    
    # Wait for Ctrl+C
    trap "echo ''; echo 'Stopping services...'; kill $BACKEND_PID 2>/dev/null; exit 0" INT
    wait
fi

cd "$PROJECT_ROOT"

