# Indonesia: Growth and Poverty

A Python research project for Development Economics at PHBS, using real data from Penn World Table 11.0 and the World Bank.

The project explores two questions:

- **Solow model:** How much growth comes from capital, labour and productivity?
- **OLS regression:** How is economic growth associated with poverty reduction?

## Run the analysis

Use Python **3.12 or later**.

```bash
git clone https://github.com/sajagsilwal123/indonesia-development-economics.git
cd indonesia-development-economics
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Data and results are already included. Use `python main.py --offline` to rerun with cached data.

## Where to start

1. Read the [seven-slide presentation summary](outputs/reports/PRESENTATION_SUMMARY.md) for the main story.
2. Explore the [notebooks](notebooks/) in order, from `01` to `06`, to follow the analysis.
3. Use the [PNG charts](outputs/figures/) and [tables](outputs/tables/) in your presentation.

For details, see the [findings](outputs/reports/EMPIRICAL_FINDINGS.md), [methodology](outputs/reports/METHODOLOGY.md), [data notes](outputs/reports/DATA_AVAILABILITY.md) and [references](references/BIBLIOGRAPHY.md).

Change study settings in `config.yaml`. Run checks with `python -m pytest -q`.

**Interpretation:** Regression results describe associations, not causal effects; significance varies across robustness checks.
