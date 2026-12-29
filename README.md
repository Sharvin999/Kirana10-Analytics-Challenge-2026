# Kirana10 Analytics Challenge 2026 — Round 1

This repository contains the reproducible Python analysis code prepared for the Kirana10 Round 1 analytics case.

## Project contents

- `Kirana10_Round1_Analysis.py` — loads the official dataset ZIP, applies the documented cleaning and analysis steps, calculates the Part A answer sheet, and exports supporting Part B analysis tables.
- `requirements.txt` — Python package dependencies.

The official challenge dataset is not included in this repository. It should be obtained from the Hack4Hack team workspace and supplied locally when running the script.

## Requirements

- Python 3.10 or later
- pandas
- numpy

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run the analysis

Place `Kirana10_Round1_Dataset.zip` in the repository folder, then run:

```bash
python Kirana10_Round1_Analysis.py --zip Kirana10_Round1_Dataset.zip --out kirana10_round1_outputs
```

The script reads the six CSV files directly from the ZIP. It does not require extracting the ZIP manually.

## Generated outputs

The output folder contains `answer_sheet.json` and supporting CSV files, including:

- Monthly clean delivered-order KPIs
- Dashboard reconciliation
- September-to-November contribution-margin bridge
- FEST50 campaign diagnostics
- City-level refund diagnostics
- Refund-anomaly and flagged-account summaries
- November store lateness and weekly lateness tables
- City-level app conversion comparison
- October marketing-channel CAC

These files are generated locally when the script runs. They are not required to be committed to the repository unless the organizers explicitly request them.

## Analysis conventions

The script implements the cleaning rules and cost model specified in the official Round 1 problem statement. It removes exact duplicate order rows, excludes QA accounts and the non-business `S000` store, converts UTC timestamps to IST for business-date calculations, and excludes cancelled orders from contribution-margin calculations. It also applies the identified Pune POS amount-unit correction to the relevant order amount fields; refunds remain in rupees as specified in the case notes.

The analysis uses the supplied data only. Any interpretation or recommendation in the final board report should be reviewed against the generated supporting tables and the official case instructions.

## Running in Google Colab

The analysis can also be run in Google Colab by uploading this Python script and the official dataset ZIP, then executing the script from a notebook cell. Do not upload the official dataset to this repository.
