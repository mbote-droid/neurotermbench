# Every workflow is one command.
SHELL := /bin/bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

UV ?= uv
RUN := $(UV) run
VERSION := $(shell sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml | head -1)
REGISTRY ?= ghcr.io/mbote-droid

.PHONY: help setup lint layout test-fast test validate seeds images clean

help:  ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

setup:  ## install the environment
	$(UV) sync

lint:  ## ruff
	$(RUN) ruff check .

layout:  ## check that every task has the right files and nothing leaks into environment/
	$(RUN) python scripts/check_layout.py

test-fast:  ## layout, generators, empty-submission controls
	$(RUN) pytest -m "not slow"

test:  ## everything, including every reference solution on its dev seeds
	$(RUN) pytest

validate:  ## run every planted-bug check and write docs/VALIDATION_REPORT.md
	$(RUN) python validation/run_all.py

seeds:  ## make hidden seeds (git-ignored) for every task
	$(RUN) python scripts/make_private_seeds.py

images:  ## build the agent and grader base images
	docker build -f docker/agent-base.Dockerfile -t $(REGISTRY)/neurotermbench-agent-base:$(VERSION) .
	docker build -f docker/grader-base.Dockerfile -t $(REGISTRY)/neurotermbench-grader-base:$(VERSION) .

clean:
	rm -rf dist results .pytest_cache .ruff_cache
