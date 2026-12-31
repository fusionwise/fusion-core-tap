.DEFAULT_GOAL := check
.PHONY: setup lint test build check dist clean

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r requirements-dev.txt

lint:
	python3 scripts/check_policy.py
	python3 scripts/check_docs.py
	.venv/bin/ruff check scripts tests
	.venv/bin/ruff format --check scripts tests
	shellcheck scripts/build-ohos.sh

build:
	.venv/bin/python scripts/build_index.py

test:
	.venv/bin/python -m pytest -q

check:
	$(MAKE) lint
	$(MAKE) build
	$(MAKE) test

dist:
	$(MAKE) check
	mkdir -p dist
	cp LICENSE dist/

clean:
	rm -rf dist .pytest_cache .ruff_cache
