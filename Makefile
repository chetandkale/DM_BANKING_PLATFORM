SHELL := /bin/bash
PY ?= python3
DBT_DIR := dbt/banking_analytics
.DEFAULT_GOAL := help

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS=":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

install: ## Install dev dependencies and pre-commit hooks
	$(PY) -m pip install -r requirements-dev.txt && pip install -e . && pre-commit install

lint: ## Ruff lint + format check + YAML lint
	ruff check . && ruff format --check . && yamllint -c .yamllint.yml .

format: ## Auto-format Python
	ruff check --fix . && ruff format .

test: ## Unit tests with coverage
	pytest tests/unit --cov --cov-report=term-missing

test-integration: ## Integration tests (needs `docker compose up -d mysql`)
	MYSQL_HOST=127.0.0.1 pytest tests/integration

dbt-deps: ## Install dbt packages
	cd $(DBT_DIR) && dbt deps

dbt-parse: ## Parse the dbt project offline (dummy CI profile, no warehouse connection)
	mkdir -p $(CURDIR)/.dbt-ci && cp $(DBT_DIR)/profiles.ci.yml $(CURDIR)/.dbt-ci/profiles.yml
	cd $(DBT_DIR) && dbt deps && dbt parse --profiles-dir $(CURDIR)/.dbt-ci

dbt-build: ## Build + test all models (uses your profile / DBT_TARGET)
	cd $(DBT_DIR) && dbt build --target $${DBT_TARGET:-dev}

dbt-docs: ## Generate dbt docs (manifest/catalog)
	cd $(DBT_DIR) && dbt docs generate --target $${DBT_TARGET:-dev}

up: ## Start local MySQL
	docker compose up -d mysql

down: ## Stop local services
	docker compose down

snowflake-bootstrap: ## Run infra/snowflake scripts in order (see script for env vars)
	./scripts/bootstrap_snowflake.sh

deploy-snowpark: ## Upload Snowpark handlers and create procedures/UDF
	./scripts/deploy_snowpark.sh

airflow-image: ## Build the Airflow image
	docker build -f airflow/Dockerfile -t banking-airflow:local .

.PHONY: help install lint format test test-integration dbt-deps dbt-parse dbt-build dbt-docs up down snowflake-bootstrap deploy-snowpark airflow-image
