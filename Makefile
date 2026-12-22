PYTHON ?= python3
BIN := .venv/bin
export PYTHONPATH := src

.PHONY: setup test lint format check naturalis inspect discover report field survey
setup:
	$(PYTHON) -m venv .venv
	$(BIN)/python -m pip install -r requirements-dev.txt

test:
	$(BIN)/python -m pytest
lint:
	$(BIN)/ruff check src tests experiments
	$(BIN)/ruff format --check src tests
format:
	$(BIN)/ruff check --fix src tests experiments
	$(BIN)/ruff format src tests
check: lint test

naturalis:
	$(PYTHON) -m skullaudit.naturalis
inspect: naturalis
	$(BIN)/python -m skullaudit.inspect_pairs
discover:
	$(PYTHON) -m skullaudit.discover
report:
	$(PYTHON) -m skullaudit.report
field:
	$(PYTHON) -m skullaudit.field
	$(PYTHON) -m skullaudit.inat
survey: naturalis
	$(PYTHON) -m skullaudit.other_classes
	$(PYTHON) -m skullaudit.mcpa
	$(PYTHON) -m skullaudit.rodents
	$(MAKE) discover
	$(MAKE) report
	$(MAKE) field
	$(PYTHON) -m skullaudit.overlap
