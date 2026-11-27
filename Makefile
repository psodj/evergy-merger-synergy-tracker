PY ?= python
export PYTHONPATH := src

.PHONY: install fetch run all demo dashboard test clean

install:          ## install dependencies
	$(PY) -m pip install -e ".[dev]"

fetch:            ## download PUDL FERC Form 1 tables, extract the Evergy utilities
	$(PY) -m synergy fetch

run:              ## run the analysis on data/interim -> outputs/
	$(PY) -m synergy run

all: fetch run    ## real data, end to end

demo:             ## SYNTHETIC fixture end to end (code test only)
	$(PY) -m synergy demo

dashboard:        ## open the Streamlit dashboard
	streamlit run dashboard/app.py

test:
	$(PY) -m pytest -q

clean:
	rm -rf data/interim data_synthetic outputs_synthetic
