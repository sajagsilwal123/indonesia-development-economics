# Executed validation

Validation completed on 7 December 2026 using Python 3.13.3 and the pinned environment. All empirical analysis uses real cached PWT/WDI observations. No synthetic data enter the research outputs.

## Pipeline execution

`python main.py` completed successfully using the downloaded cache. `python main.py --offline` also completed successfully, including all figures, tables, regressions, scenarios and generated research reports. The complete offline command requires no external network calls.

An independent SHA-256 comparison of the cleaned data, all numerical CSV tables and simulated trajectories confirms byte-for-byte equality across normal cached and offline executions. See `reproducibility_check.json` for the exact count and the preceding `reproducibility_baseline.json` for the compared hashes. Excel containers may include creation metadata, so equality is assessed on their numerical CSV counterparts rather than binary export timestamps.

## Automated tests

**31 tests passed**. The full run used `python -m pytest -q --junitxml=outputs/reports/pytest_results.xml`. Tests cover schema and duplicates; missing/nonpositive data; calendar gaps and logarithmic changes; checksum verification and tamper detection; growth reconciliation; invalid parameters; equilibrium; numerical versus analytical Solow solutions and long-horizon convergence; closed-form versus Statsmodels OLS; sample construction; covariance invariance and directional p-values; table/figure generation; and executed notebook outputs. No tests were skipped in the final suite.

## Notebook execution

All six notebooks executed successfully through nbclient using the same interpreter as the analysis. Every code cell has an execution count, and there are zero error outputs. Original analysis logic remains inside reusable modules. The local kernels required permission to bind localhost sockets in this environment; no remote notebook service was used.

## Mathematical and empirical checks

- PWT workbook SHA-1 exactly matches the publisher's Dataverse version 2.0 catalog: `f6045409aae2b7e468ba7e97952cbd7cd530a9eb`.
- Country keys are IDN; no duplicate years enter the cleaned dataset. Missing poverty is never interpolated or carried forward.
- The national baseline uses 2006–2025 March levels, producing 19 consecutive annual changes ending in 2007–2025. Its WDI rates match independent BPS March figures within the published rounding tolerance.
- Capital, labour and residual contributions reconcile to GDP log growth with maximum computed absolute discrepancy **0.0** in decimal log units.
- Calibrated and scenario parameters satisfy positive-steady-state conditions. Evaluating the capital drift at k* yields numerical zero. solve_ivp is checked against the exact transformation v=k^(1−α), not just against itself.
- Scenario initial effective capital is identical, and investment shocks leave the long-run output-per-worker growth parameter g unchanged.
- OLS coefficients match an independent closed-form computation in algorithm tests. HC3/HAC leave point estimates unchanged. Directional p-values use the correct lower-tail t probability, including positive-coefficient cases in the implementation.
- The 2020 observation has leverage about **0.918** and Cook's distance about **17.32**; it remains in the baseline. This explains the need to emphasize HC3 and prespecified sample sensitivity. The report does not treat conventional significance as robust causal evidence.
- All seven academic DOI records were retrieved from Crossref and checked for expected titles. Complete metadata and BibTeX are included.

## Artifact and visual checks

There are 24 research chart designs and 10 presentation variants, each in PNG (300 DPI): **34 figure files**. Following the PNG-only cleanup, PDF and SVG chart copies were removed and the shared exporter generates only PNG. Tables are exported to CSV, Excel and LaTeX. The historical decomposition and coefficient-comparison presentation figures were visually inspected for negative stacking, totals, confidence intervals, labels and source footers. Additional figures use the same shared export/layout function.

After the cleanup, the targeted artifact test passed. A direct exporter smoke check produced only the research PNG and presentation PNG; a directory check confirmed 34 PNG charts and zero PDF/SVG chart copies.

## Explicit limitations and retained warnings

The official PWT object-storage redirect could not be downloaded directly. The accepted mirror is byte-identical to the authoritative catalog checksum. Optional PWT documentation PDFs and a BPS page download remain inaccessible in this environment; exact manual URLs are supplied, and variable definitions were verified from the official workbook Legend and WDI metadata. Economic datasets and required definition metadata are available offline.

Statsmodels diagnostic functions emit future-return-type warnings under the pinned 0.15 release; they were not suppressed. Jupyter emitted a localhost TCP-transport warning; kernels were local and shut down after execution. Neither warning invalidates completed analysis. Jarque–Bera was deliberately marked unavailable for N=19, rather than forcing a weak small-sample normality test. ADF and other diagnostics retain their small-sample limitations. International survey-round metadata is incomplete in WDI, so the alternative international poverty regression is exploratory. March poverty versus full-year GDP timing, rounded rates, omitted variables and endogeneity prevent causal interpretation.
