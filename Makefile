PYTHON = python

.PHONY: run test benchmark

run:
	$(PYTHON) -m src.cli --face 1000 --coupon 0.05 --frequency 2 --maturity 2031-12-31 --settlement 2026-12-05 --yield 0.06 --day-count 30/360

test:
	$(PYTHON) -m unittest discover -s tests -v

benchmark:
	$(PYTHON) benchmark.py
