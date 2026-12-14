PY ?= python
CONFIG ?= configs/experiment.json

.PHONY: all test simulate wear-level report fit sample clean

all: simulate wear-level report

test:
	$(PY) -m unittest discover -s tests -v

simulate:
	$(PY) -m nand_endurance simulate --config $(CONFIG)

wear-level:
	$(PY) -m nand_endurance wear-level --config $(CONFIG)

report:
	$(PY) -m nand_endurance report

fit:
	$(PY) -m nand_endurance fit --measurements data/raw/pe_cycle_sample.csv

sample:
	$(PY) scripts/make_sample_data.py

clean:
	$(PY) -c "import shutil,pathlib;[shutil.rmtree(p) for p in ['data/processed','results'] if pathlib.Path(p).exists()]"
