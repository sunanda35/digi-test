# Convenience wrappers. Everything runs on the bare Python 3 standard library;
# there is nothing to install. `python3` is assumed to be Python >= 3.9.

PYTHON ?= python3

.PHONY: help test lint report validate clean

help:
	@echo "make test      - run the full unit + integration test suite"
	@echo "make lint      - run the pylint review gate (score must be >= 9.0)"
	@echo "make report    - run all matchers over the dataset, print + write out/"
	@echo "make validate  - load and validate the dataset only"
	@echo "make clean     - remove generated artefacts"

test:
	$(PYTHON) -m unittest discover -s tests -v

# Review gate. pylint is DEV-ONLY tooling (not a runtime dependency); install it
# with `$(PYTHON) -m pip install pylint`. Config + documented disables live in
# pyproject.toml [tool.pylint]; fail-under=9.0 makes a low score exit non-zero.
lint:
	$(PYTHON) -m pylint namematch tests run.py

report:
	$(PYTHON) -m namematch.report

validate:
	$(PYTHON) -c "from namematch.dataset import load_dataset; \
	p = load_dataset(); print(f'OK: {len(p)} pairs validated')"

clean:
	rm -rf out __pycache__ */__pycache__
