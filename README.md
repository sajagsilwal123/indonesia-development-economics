# Indonesia: economic growth and poverty reduction

A complete empirical Python project for a master's Development Economics presentation at PHBS. It implements **two economic models only**: the standard Solow growth model (including historical growth accounting) and log-difference growth–poverty OLS. Actual official historical data, processed datasets, executed notebooks, figures, tables and reports are included.

## Start here

- [Empirical findings](outputs/reports/EMPIRICAL_FINDINGS.md): calculated estimates, diagnostics, robustness and interpretation.
- [Seven-slide presentation narrative](outputs/reports/PRESENTATION_SUMMARY.md): approximately nine minutes, chart filenames and speaker notes.
- [Data availability](outputs/reports/DATA_AVAILABILITY.md): versions, coverage, survey timing and acquisition limitations.
- [Methodology](outputs/reports/METHODOLOGY.md): equations, calibration, assumptions and limitations.
- [Verified bibliography](references/BIBLIOGRAPHY.md) and [BibTeX](references/references.bib).

## Setup and execution

Tested with Python **3.13.3** on macOS ARM. The pinned NumPy/SciPy releases require Python **3.12 or later**, satisfying the project's Python 3.11-or-later requirement. Use a virtual environment. No database or frontend is required.

```bash
git clone https://github.com/sajagsilwal123/indonesia-development-economics.git
cd indonesia-development-economics
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

`requirements.txt` pins all directly used libraries; `requirements.lock.txt` captures the complete tested environment. For the exact tested environment, install the latter instead. The lock contains platform-specific dependencies and is intended for macOS; direct requirements are the portable entry point. If your pip configuration forces user installs inside a virtual environment, use `python -m pip --isolated install -r requirements.txt`.

All original data and required metadata are cached, so the complete included analysis also runs without network access:

```bash
python main.py --offline
python build_notebooks.py --execute-only
python -m pytest -q
```

`main.py` downloads missing sources, verifies bytes/metadata, cleans/merges, describes data, calibrates, decomposes growth, simulates, estimates OLS, runs diagnostics/robustness and exports all results. It writes clear logs to `outputs/reports/pipeline.log`. A missing required source or invalid dataset raises an error; no synthetic replacement is used. `--skip-figures` recomputes tables/reports quickly. `--config path.yaml` uses an alternative configuration.

`build_notebooks.py --execute-only` executes the six existing notebooks using the current Python interpreter. `build_notebooks.py --execute` regenerates them from explanatory source cells and then executes them. A local Jupyter kernel needs permission to bind localhost sockets; no external server is contacted for notebook execution. Start `jupyter lab` from the activated environment for interactive exploration.

## Main findings from the included vintage

- Growth accounting, 1970–2023 (54 end-year observations): average annual log GDP growth **5.473%**, comprising capital **3.193**, labour **1.316** and the TFP residual **0.965** log percentage points. Contributions reconcile exactly within floating-point tolerance.
- Baseline 2000–2019 calibration: α=0.4918, investment s=0.2947, employment log growth n=0.01955, residual-derived g=0.02849 and depreciation δ=0.03893. Savings/GDP=0.2820, distinct from investment.
- Baseline model k*=11.035, y*=3.257 and c*=2.297 are **normalized theoretical quantities**, not observed currency amounts. The local convergence half-life is 15.68 years. Six conditional 50-year scenarios distinguish transitional effects from long-run worker-output growth g.
- National poverty OLS, 2007–2025 growth endpoints (N=19): elasticity **−1.409**, conventional SE 0.368, 95% CI [−2.185, −0.633], two-sided p=0.00134 and R²=0.463.
- This significance is **sensitive**: HC3's interval [−5.852, 3.033] includes zero, as do both national subsample intervals. HAC remains significant but does not settle the high-leverage sensitivity. The international $3.00/day (2021 PPP) check is also imprecise. Do not present a uniformly robust or causal growth–poverty effect.

## Data provenance and survey decisions

PWT 11.0 is obtained from the [official Groningen page](https://www.rug.nl/ggdc/productivity/pwt/) / [Dataverse DOI](https://doi.org/10.34894/FABVLR). This copy matches Dataverse catalog version 2.0, file 554105, publisher SHA-1 `f6045409aae2b7e468ba7e97952cbd7cd530a9eb`. The official object-storage endpoint failed TLS access during acquisition. A mirror supplied **identical bytes**, verified against the publisher catalog. Mirror URL, official catalog, SHA-256 and retrieval dates are retained. The unused original-release candidate is preserved separately and never enters analysis.

WDI observations and definitions are downloaded using the World Bank API, source 2, ISO3 `IDN`, with footnotes enabled. The included source last-updated date is **2026-11-11**. Variables: `NY.GNS.ICTR.ZS`, `NE.GDI.TOTL.ZS`, `NY.GDP.PCAP.KD`, `SI.POV.NAHC` and `SI.POV.DDAY`. The last is now **$3.00/day, 2021 PPP**, not its former threshold. The international series comes from PIP through WDI; different PPP vintages are never combined.

National poverty target history begins in 2000, but the baseline level-data window begins in **2006**, matching annual March BPS observations. Growth endpoints therefore begin in 2007. WDI's annual rates are rounded to 0.1 percentage point and checked against BPS March rates. March and September are not mixed. Survey redesigns remain a comparability limitation. Same-year calendar GDP and March poverty are not perfectly aligned; this is documented rather than treated as causal timing. International survey-round comparability is incompletely exposed in WDI, so that robustness check is exploratory.

Raw data never get overwritten by a normal run. Cached bytes are checked against their saved SHA-256; modified files fail validation. To update a vintage, preserve the old project/cache first, acquire new source files into a separate copy and review all metadata, poverty reference checks and findings. New poverty years require a verified BPS March reference before they can enter the national baseline. See `data/metadata/download_manifest.json`, `wdi_vintages.json`, original definitions and `poverty_reference_audit.csv`.

## If downloading fails

1. **PWT:** open the official Groningen page, choose **Excel** and save as `data/raw/pwt110.xlsx`. Save the publisher catalog API response as `data/metadata/pwt_dataverse_catalog.json`. The workbook must match the catalog's SHA-1. The built-in network collector can fall back to a byte-verified mirror.
2. **WDI:** for each indicator above, download `https://api.worldbank.org/v2/country/IDN/indicator/INDICATOR?format=json&per_page=20000&footnote=y` to `data/raw/wdi_INDICATOR.json`. Download `https://api.worldbank.org/v2/indicator/INDICATOR?format=json` to `data/metadata/wdi_definition_INDICATOR.json`. Preserve complete JSON, including null years and metadata.
3. **Documentation:** official PWT guide is `https://dataverse.nl/api/access/datafile/554025`; What is New is file `554031`. Save as `data/metadata/pwt110_user_guide.pdf` and `pwt110_whats_new.pdf`. These optional PDFs failed storage access here; the verified workbook Legend supplies authoritative variable definitions. Some BPS pages reject automated Requests with HTTP 403; the report cites the primary pages verified through web access. Actual failures are recorded in `acquisition_status.json`.
4. **Literature:** cached Crossref records validate all seven DOI titles/authors/publication details. Missing records can be downloaded using the exact URLs constructed in `src/data_collection.py`.

After manual acquisition, run `python main.py --offline`. A file without adjacent provenance is registered honestly with an unknown original retrieval time; it is not given an invented acquisition date. Existing provenance and publisher checksum checks still apply. Optional-document failures do not block verified economic analysis.

## Configuration and outputs

`config.yaml` controls historical and regression boundaries, the March-consistent national start, calibration windows, simulation length/initial capital, request settings and output paths. All analytical modules live in `src/`; notebooks call these modules rather than copy their logic.

```text
data/raw/              original workbook and WDI JSON, adjacent provenance
data/processed/        cleaned annual panel and actual regression samples
data/metadata/         official definitions, publisher catalog, coverage/missingness, audit
notebooks/             six executed explanatory notebooks
src/                   reusable collection, preprocessing, economics and chart modules
outputs/figures/        descriptive, solow and poverty charts
outputs/tables/         CSV + Excel + LaTeX research tables
outputs/regression/     full Statsmodels baseline summary
outputs/simulations/    all 50-year scenario trajectories
outputs/reports/        four research reports, results JSON and validation records
references/            DOI-verified bibliography and report source template
tests/                 mathematical, data, regression and artifact checks
```

The pipeline exports **24 research charts plus 10 presentation variants** (34 figures total), each as a 300-DPI PNG only. Tables export to CSV, XLSX and LaTeX. All figures display source and sample information, white backgrounds, consistent colors and units. Period decomposition handles negative stacked contributions. Scenario output and consumption trajectories use model units; worker-output paths use a common starting index. Regression bands are confidence intervals for the conditional fitted **mean**, not prediction intervals for individual observations.

## Validation and interpretation

Automated tests cover schema/duplicates, missing levels, exact calendar differences, log calculations, official checksums/cache tampering, accounting reconciliation, invalid parameters, steady-state equilibrium, simulation convergence versus the analytical solution, OLS versus the closed-form estimator, regression sample construction, covariance coefficient invariance, generated artifacts and successfully executed notebooks. Small test fixtures validate algorithms only and never enter empirical outputs.

Statsmodels 0.15 emits forward-compatibility warnings for diagnostic result return types; they are retained rather than suppressed. They do not indicate invalid estimates. Optional-document failures are logged explicitly. Jarque–Bera is deliberately not forced for N=19. Neither insignificant diagnostics nor robust standard errors cure short-sample, timing, measurement or omitted-variable limitations.

See `outputs/reports/VALIDATION.md` for the final executed checks. The models cannot identify policy causality, measure environmental sustainability or establish a welfare-optimal investment rate. Literature supplies context, not fabricated priors or assumed coefficient signs.
