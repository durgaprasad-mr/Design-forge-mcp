# Makefile — convenience targets; see README.md for the full setup.

.PHONY: python java run test

python:
	cd python && python3 -m venv .venv && .venv/bin/pip install -U pip && .venv/bin/pip install -e .

java:
	cd java && mvn clean package

# Starts the MCP server on stdin/stdout using the project virtual environment.
run:
	python/.venv/bin/python -m design_forge.server

test:
	python/.venv/bin/python -m pip install -q pytest
	python/.venv/bin/python -m pytest -q tests python/tests
