# GrowthLens Makefile
# Targets for environment setup, validation, and testing.

SHELL := /bin/bash
VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
DBT := $(HOME)/.local/bin/dbt
PROJECT_DIR := analytics_engineering
PROFILES_DIR := $(HOME)/.dbt

.PHONY: help setup install validate test lint dbt-debug jupyter-kernel clean

help:
	@echo "GrowthLens - available targets:"
	@echo "  setup           Create venv and install Python dependencies"
	@echo "  install         Install/refresh Python dependencies from requirements.txt"
	@echo "  validate        Run lint, type/import checks, tests, and dbt debug"
	@echo "  test            Run pytest test suite"
	@echo "  lint            Run SQLFluff lint on SQL files"
	@echo "  dbt-debug       Validate dbt project and DuckDB connection"
	@echo "  jupyter-kernel  Register the GrowthLens Jupyter kernel"
	@echo "  clean           Remove venv, dbt artifacts, and local DuckDB database"

setup:
	@echo "Creating Python 3.12 virtual environment..."
	python3.12 -m venv $(VENV)
	@echo "Upgrading pip, setuptools, wheel..."
	$(PIP) install --upgrade pip setuptools wheel
	@echo "Installing dependencies from requirements.txt..."
	$(PIP) install -r requirements.txt
	@echo "Setup complete. Activate with: source $(VENV)/bin/activate"

install:
	$(PIP) install -r requirements.txt

validate: lint dbt-debug
	@echo "Running import smoke tests..."
	$(PYTHON) -c "import pandas, numpy, scipy, statsmodels, matplotlib, seaborn, duckdb, pyarrow, pandera, sqlfluff; print('imports OK')"
	$(PIP) check
	@echo "Running pytest..."
	$(PYTHON) -m pytest tests/ -v

test:
	$(PYTHON) -m pytest tests/ -v

lint:
	sqlfluff lint

dbt-debug:
	$(DBT) debug --project-dir $(PROJECT_DIR) --profiles-dir $(PROFILES_DIR)

jupyter-kernel:
	$(PYTHON) -m ipykernel install --user --name growthlens --display_name "GrowthLens (Python 3.12)"

clean:
	rm -rf $(VENV) target database/*.duckdb database/*.duckdb.wal
	@echo "Cleaned venv, dbt artifacts, and local DuckDB database."
