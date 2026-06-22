.PHONY: install test lint clean docker-build docker-run

install:
	pip install -r requirements.txt
	pip install -e .

test:
	python -m pytest tests/ -v --cov=chaosforge --cov-report=term-missing

lint:
	ruff check chaosforge/

clean:
	rm -rf build/ dist/ *.egg-info/ .pytest_cache/ __pycache__/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

docker-build:
	docker build -t chaosforge:latest .

docker-run:
	docker run --rm chaosforge:latest --help

template:
	chaosforge validate experiment.yaml
