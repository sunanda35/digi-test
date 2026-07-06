# Convenience wrappers. Everything runs on the bare Python 3 standard library;
# there is nothing to install. `python3` is assumed to be Python >= 3.9.

PYTHON ?= python3

.PHONY: help test report validate clean

help:
	@echo "make test      - run the full unit + integration test suite"
	@echo "make report    - run all matchers over the dataset, print + write out/"
	@echo "make validate  - load and validate the dataset only"
	@echo "make clean     - remove generated artefacts"

test:
	$(PYTHON) -m unittest discover -s tests -v

report:
	$(PYTHON) -m namematch.report

validate:
	$(PYTHON) -c "from namematch.dataset import load_dataset; \
	p = load_dataset(); print(f'OK: {len(p)} pairs validated')"

clean:
	rm -rf out __pycache__ */__pycache__
