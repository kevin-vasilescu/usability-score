.PHONY: test lint golden demo

test:
	python -m pytest

lint:
	ruff check .
	mypy --strict src

golden:
	python -m tests.regen_golden

demo:
	python -m usability_score sus examples/sus.csv --format html --out docs/demo/index.html
