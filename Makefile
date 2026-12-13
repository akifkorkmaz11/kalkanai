# KalkanAI task runner. On Windows without `make`, run the python commands
# shown on the right-hand side directly.
PYTHON ?= python

.PHONY: data test lint security benchmark indomain demo figures report presentation all

data:
	$(PYTHON) data/build_dataset.py

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check src tests data benchmarks report presentation

security:
	$(PYTHON) -m bandit -q -r src
	$(PYTHON) -m pip_audit -r requirements.txt

benchmark: data
	$(PYTHON) benchmarks/evaluate.py
	$(PYTHON) benchmarks/in_domain.py

indomain:
	$(PYTHON) benchmarks/in_domain.py

figures:
	$(PYTHON) benchmarks/evaluate.py --figures-only

demo:
	$(PYTHON) src/agent_demo/run_demo.py --shield off --scenario all
	$(PYTHON) src/agent_demo/run_demo.py --shield on --scenario all

report:
	$(PYTHON) report/build_docx.py
	$(PYTHON) report/check_report.py

presentation:
	$(PYTHON) presentation/build_pptx.py

all: test benchmark report presentation
