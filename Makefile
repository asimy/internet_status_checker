.PHONY: help install install-dashboard run test lint format check build clean dashboard

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

install: ## Install dependencies
	uv sync

install-dashboard: install ## Install dashboard dependencies (marimo, plotly, pandas)
	uv sync --group dashboard

run: ## Run the menu bar app
	uv run main.py

test: ## Run tests
	uv run pytest

test-verbose: ## Run tests with verbose output
	uv run pytest -v

lint: ## Run linter
	uv run ruff check .

format: ## Format code
	uv run ruff format .

check: lint test ## Run lint and tests

build: install ## Build standalone .app bundle
	uv run pyinstaller InternetStatusChecker.spec --noconfirm
	@echo "Built: dist/Internet Status Checker.app"

build-zip: build ## Build .app and zip it for distribution
	cd dist && zip -r "../InternetStatusChecker-macos.zip" "Internet Status Checker.app"
	@echo "Zipped: InternetStatusChecker-macos.zip"

install-app: build ## Build and copy to /Applications
	cp -r "dist/Internet Status Checker.app" /Applications/
	@echo "Installed to /Applications/Internet Status Checker.app"

dashboard: install-dashboard ## Launch the interactive dashboard
	uv run marimo edit dashboard.py

clean: ## Remove build artifacts
	rm -rf build dist *.zip
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
