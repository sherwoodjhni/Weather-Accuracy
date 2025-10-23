.PHONY: help dev start stop restart status logs logs-backend logs-frontend clean test data-pipeline health

# Default target
.DEFAULT_GOAL := help

# Color output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Weather Prediction Agent - Development Commands$(NC)"
	@echo "=================================================="
	@echo ""
	@echo "$(GREEN)Quick Start:$(NC)"
	@echo "  make dev          - Start all services (MongoDB, Backend, Frontend)"
	@echo "  make stop         - Stop all services"
	@echo "  make restart      - Restart all services"
	@echo ""
	@echo "$(GREEN)Available Commands:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(BLUE)%-18s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(YELLOW)Services:$(NC)"
	@echo "  Frontend: http://localhost:3000"
	@echo "  Backend:  http://localhost:8000"
	@echo "  MongoDB:  mongodb://localhost:27017"

dev: ## Start all services in development mode
	@echo "$(GREEN)Starting Weather Prediction Agent...$(NC)"
	@bash scripts/dev-start.sh

start: dev ## Alias for 'dev'

stop: ## Stop all services
	@echo "$(YELLOW)Stopping all services...$(NC)"
	@bash scripts/dev-stop.sh

restart: stop ## Restart all services
	@echo "$(BLUE)Restarting services...$(NC)"
	@sleep 2
	@make dev

status: ## Check status of all services
	@echo "$(BLUE)Service Status:$(NC)"
	@echo ""
	@echo -n "MongoDB:  "
	@if pgrep -x mongod > /dev/null; then echo "$(GREEN)Running$(NC)"; else echo "$(RED)Stopped$(NC)"; fi
	@echo -n "Backend:  "
	@if lsof -ti:8000 > /dev/null 2>&1; then echo "$(GREEN)Running on :8000$(NC)"; else echo "$(RED)Stopped$(NC)"; fi
	@echo -n "Frontend: "
	@if lsof -ti:3000 > /dev/null 2>&1; then echo "$(GREEN)Running on :3000$(NC)"; else echo "$(RED)Stopped$(NC)"; fi

health: ## Check health of all services (with API calls)
	@echo "$(BLUE)Health Check:$(NC)"
	@echo ""
	@echo -n "MongoDB:  "
	@if pgrep -x mongod > /dev/null; then echo "$(GREEN)Connected$(NC)"; else echo "$(RED)Not running$(NC)"; fi
	@echo -n "Backend:  "
	@if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then echo "$(GREEN)Healthy$(NC)"; else echo "$(RED)Not responding$(NC)"; fi
	@echo -n "Frontend: "
	@if curl -s http://localhost:3000 > /dev/null 2>&1; then echo "$(GREEN)Healthy$(NC)"; else echo "$(RED)Not responding$(NC)"; fi

logs: ## Show logs from all services
	@echo "$(BLUE)Viewing logs (Ctrl+C to exit)...$(NC)"
	@echo ""
	@tail -f logs/*.log 2>/dev/null || echo "$(YELLOW)No log files found in logs/$(NC)"

logs-backend: ## Show backend logs only
	@echo "$(BLUE)Backend Logs (Ctrl+C to exit)...$(NC)"
	@tail -f logs/backend.log 2>/dev/null || echo "$(YELLOW)Backend log not found$(NC)"

logs-frontend: ## Show frontend logs only
	@echo "$(BLUE)Frontend Logs (Ctrl+C to exit)...$(NC)"
	@tail -f logs/frontend.log 2>/dev/null || echo "$(YELLOW)Frontend log not found$(NC)"

clean: ## Stop services and clean temporary files
	@echo "$(YELLOW)Cleaning up...$(NC)"
	@make stop
	@rm -rf logs/*.log
	@rm -rf __pycache__
	@rm -rf backend/__pycache__
	@rm -rf backend/*/__pycache__
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@echo "$(GREEN)Cleanup complete$(NC)"

install: ## Install all dependencies
	@echo "$(BLUE)Installing dependencies...$(NC)"
	@echo ""
	@echo "$(YELLOW)Installing Python dependencies...$(NC)"
	@source venv/bin/activate && pip install -r requirements.txt
	@echo ""
	@echo "$(YELLOW)Installing frontend dependencies...$(NC)"
	@cd frontend && npm install
	@echo ""
	@echo "$(GREEN)All dependencies installed$(NC)"

setup: ## Initial setup (create venv, install dependencies)
	@echo "$(BLUE)Setting up project...$(NC)"
	@echo ""
	@echo "$(YELLOW)Creating virtual environment...$(NC)"
	@python3 -m venv venv
	@echo ""
	@make install
	@echo ""
	@echo "$(GREEN)Setup complete! Run 'make dev' to start.$(NC)"

data-pipeline: ## Run the complete data pipeline (fetch → patterns → embeddings → chroma)
	@echo "$(BLUE)Running data pipeline...$(NC)"
	@bash scripts/run-data-pipeline.sh

data-fetch: ## Fetch historical weather data
	@echo "$(YELLOW)Fetching historical data...$(NC)"
	@source venv/bin/activate && python scripts/fetch_historical_data.py

data-mongo: ## Load historical data to MongoDB
	@echo "$(YELLOW)Loading data to MongoDB...$(NC)"
	@source venv/bin/activate && python scripts/load_historical_to_mongo.py

data-patterns: ## Create weather patterns
	@echo "$(YELLOW)Creating weather patterns...$(NC)"
	@source venv/bin/activate && python scripts/create_weather_patterns.py

data-embeddings: ## Generate embeddings
	@echo "$(YELLOW)Generating embeddings...$(NC)"
	@source venv/bin/activate && python scripts/generate_embeddings.py

data-chroma: ## Upload to Chroma Cloud
	@echo "$(YELLOW)Uploading to Chroma...$(NC)"
	@source venv/bin/activate && python scripts/load_to_chroma.py

test: ## Run tests
	@echo "$(BLUE)Running tests...$(NC)"
	@source venv/bin/activate && python -m pytest tests/ -v

test-setup: ## Test system setup
	@echo "$(BLUE)Testing setup...$(NC)"
	@source venv/bin/activate && python test_setup.py

shell-backend: ## Open Python shell with backend context
	@echo "$(BLUE)Opening Python shell...$(NC)"
	@cd backend && source ../venv/bin/activate && python

shell-frontend: ## Open Node.js shell with frontend context
	@echo "$(BLUE)Opening Node.js shell...$(NC)"
	@cd frontend && npm run shell || node

format: ## Format code (Python & TypeScript)
	@echo "$(BLUE)Formatting code...$(NC)"
	@source venv/bin/activate && black backend/ scripts/ || echo "$(YELLOW)black not installed$(NC)"
	@cd frontend && npm run format || echo "$(YELLOW)No format script in package.json$(NC)"

lint: ## Lint code
	@echo "$(BLUE)Linting code...$(NC)"
	@source venv/bin/activate && flake8 backend/ scripts/ || echo "$(YELLOW)flake8 not installed$(NC)"
	@cd frontend && npm run lint || echo "$(YELLOW)No lint script in package.json$(NC)"

backup-db: ## Backup MongoDB database
	@echo "$(BLUE)Backing up database...$(NC)"
	@mkdir -p backups
	@mongodump --db weather_prediction --out backups/backup_$(shell date +%Y%m%d_%H%M%S)
	@echo "$(GREEN)Backup complete$(NC)"

restore-db: ## Restore MongoDB database (usage: make restore-db BACKUP=backup_20231021_120000)
	@if [ -z "$(BACKUP)" ]; then \
		echo "$(RED)Usage: make restore-db BACKUP=backup_20231021_120000$(NC)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Restoring database from $(BACKUP)...$(NC)"
	@mongorestore --db weather_prediction backups/$(BACKUP)/weather_prediction
	@echo "$(GREEN)Restore complete$(NC)"

docker-build: ## Build Docker images (if Docker is set up)
	@echo "$(BLUE)Building Docker images...$(NC)"
	@docker-compose build

docker-up: ## Start services with Docker
	@echo "$(BLUE)Starting services with Docker...$(NC)"
	@docker-compose up -d

docker-down: ## Stop Docker services
	@echo "$(BLUE)Stopping Docker services...$(NC)"
	@docker-compose down

info: ## Show project information
	@echo "$(BLUE)Project Information$(NC)"
	@echo "=================================================="
	@echo ""
	@echo "$(GREEN)Project:$(NC) Weather Prediction Agent"
	@echo "$(GREEN)Backend:$(NC) FastAPI + LangGraph + Gemini"
	@echo "$(GREEN)Frontend:$(NC) Next.js + React"
	@echo "$(GREEN)Database:$(NC) MongoDB + Chroma Cloud"
	@echo "$(GREEN)Data:$(NC) 10 years (2015-2024), 7,298 patterns"
	@echo ""
	@echo "$(GREEN)Tools:$(NC)"
	@echo "  • get_current_weather"
	@echo "  • get_week_forecast"
	@echo "  • predict_forecast_accuracy"
	@echo "  • find_similar_historical_days"
	@echo ""
	@echo "$(YELLOW)Quick Start:$(NC) make dev"
	@echo "$(YELLOW)Help:$(NC) make help"

