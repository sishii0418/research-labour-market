# research-labour-market
Exploring UK labour market and thinking about macroeconomic models [exploratory status]

## UK labour-market flows

The first empirical pass compares vacancies, Labour Force Survey transitions,
and payroll flows. It uses 2019 as a pre-pandemic benchmark and 2022 as a
benchmark for the rebound.

- [Data sources and definitions](data/README.md)
- [Analysis script](code/analysis/uk_labour_flows.py)
- Cleaned quarterly LFS and vacancy series and monthly payroll series in `data/processed/`
- Figure in `results/figures/uk_labour_flows.png`
- Comparison table in `results/tables/uk_labour_flows.csv`
- Dated HTML report in `reports/YYYYMMDD_uk_youth_labour_market_by_education_status.html` with the A06 education breakdown and wider labour-market comparisons

With the files from the listed ONS releases in place, run from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python code/analysis/uk_labour_report.py
```

Run `python code/analysis/uk_labour_flows.py` to regenerate the flows analysis alone.
