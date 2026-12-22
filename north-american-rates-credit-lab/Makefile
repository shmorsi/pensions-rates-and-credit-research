.PHONY: all fetch analyze backtest charts report test clean

PYTHON := .venv/bin/python
PYTEST := .venv/bin/pytest

all: fetch analyze backtest charts report test

fetch:
	$(PYTHON) -m src.data_fetch

analyze:
	$(PYTHON) -m src.curve_models

backtest:
	$(PYTHON) -m src.backtest

charts:
	$(PYTHON) -m src.charts

report:
	$(PYTHON) -m src.build_report

test:
	$(PYTEST) -v
