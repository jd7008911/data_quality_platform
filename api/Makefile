.PHONY: help install dev test test-cov lint run \
       docker-up docker-down docker-build docker-logs clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# --- Setup ---

install: ## Install dependencies
	python3 -m venv venv
	. venv/bin/activate && pip install --upgrade pip && pip install -r ../requirements.txt aiosqlite

dev: install ## Install with dev extras and pre-commit hooks
	. venv/bin/activate && pip install ruff pre-commit && pre-commit install || true

# --- Testing ---

test: ## Run tests
	. venv/bin/activate && python -m pytest tests/ -v

test-cov: ## Run tests with coverage report
	. venv/bin/activate && cd .. && python -m pytest api/tests/ -v --cov=api --cov-report=term-missing --cov-report=html

# --- Linting ---

lint: ## Run linter
	. venv/bin/activate && cd .. && python -m ruff check api/ api/tests/

format: ## Auto-format code
	. venv/bin/activate && cd .. && python -m ruff format api/ api/tests/

# --- Run ---

run: ## Start the API server locally
	. venv/bin/activate && cd .. && uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# --- Docker ---

docker-up: ## Start all services via Docker Compose
	cd .. && docker compose up -d

docker-down: ## Stop all Docker Compose services
	cd .. && docker compose down

docker-build: ## Rebuild Docker images
	cd .. && docker compose build --no-cache

docker-logs: ## Tail Docker Compose logs
	cd .. && docker compose logs -f

# --- Cleanup ---

clean: ## Remove build artifacts and caches
	rm -rf __pycache__ .pytest_cache htmlcov .coverage test.db
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete 2>/dev/null || true
