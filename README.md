# APMCM Problem C Modeling Workspace

This workspace implements four tasks (Q1–Q4) with complete, modular Python pipelines. All inputs/outputs are JSON, and all visualizations are in English.

## Quick Start (Windows PowerShell)

1) Create a virtual environment and install dependencies:

```pwsh
python -m venv .venv
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
```

2) Prepare input JSONs under each `Qx/` folder. See each `input_schema.json` and `example_input.json`.

3) Run tasks:

```pwsh
python run_all.py
# or run individually
python Q1/main.py --input Q1/input.json
python Q2/main.py --input Q2/input.json
python Q3/main.py --input Q3/input.json
python Q4/main.py --input Q4/input.json
```

Outputs are saved into `Qx/outputs/` and figures into `Qx/figures/`.

## Folder Structure
- Q1: China pet industry analysis and ARIMAX forecast
- Q2: Global pet food demand forecast (panel + ARIMAX)
- Q3: China pet food production/export forecast (system + VAR + ensemble)
- Q4: Policy scenarios and strategy analysis (structural break + scenarios)
- common: shared utilities for JSON I/O and plotting

## Notes
- All models use only local JSON inputs; no network calls.
- Unknown details are clarified in each module's docstring and schema. Adjust as needed to your data availability.
