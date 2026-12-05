# ─────────────────────────────────────────────
#  PCCE – Makefile
# ─────────────────────────────────────────────

PYTHON  ?= python
VENV    := .venv
PIP     := $(VENV)/Scripts/pip
PYTEST  := $(VENV)/Scripts/pytest

.PHONY: setup test smoke eval-ablation lint clean

## Create virtual-env, install deps, install pre-commit hooks
setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	$(VENV)/Scripts/pre-commit install
	@echo "Setup complete."

## Run the full test suite
test:
	$(PYTEST) tests/ -v

## Quick end-to-end smoke test (single chunk retrieval + one tool call)
smoke:
	$(PYTHON) -m pcce.smoke

## Run the five-configuration ablation study
eval-ablation:
	$(PYTHON) -m eval.ablation_runner

## Lint with ruff
lint:
	$(VENV)/Scripts/ruff check . --fix

## Remove generated artefacts
clean:
	Remove-Item -Recurse -Force $(VENV) -ErrorAction SilentlyContinue
	Remove-Item -Recurse -Force __pycache__ -ErrorAction SilentlyContinue
	Remove-Item -Recurse -Force .pytest_cache -ErrorAction SilentlyContinue
