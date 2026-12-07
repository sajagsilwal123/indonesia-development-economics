"""Write empirical prose from computed quantities and publisher metadata."""
import json
import re
from pathlib import Path
import pandas as pd
from .common import json_write
from .data_collection import DOIS, INDICATORS

def markdown_table(frame, digits=3):
    def cell(value):
        if isinstance(value, float):
            return f'{value:.{digits}f}'
        return str(value).replace('|', '/')
    return '\n'.join(['| ' + ' | '.join(map(str, frame.columns)) + ' |',
                       '| ' + ' | '.join(['---'] * len(frame.columns)) + ' |'] +
                      ['| ' + ' | '.join(cell(x) for x in row) + ' |' for row in frame.itertuples(index=False, name=None)])

def bibliography(config):
    folder = Path(__file__).resolve().parents[1] / 'references'
    folder.mkdir(exist_ok=True)
    lines, bib = ['# Verified bibliography', '', 'Publication details below come from cached Crossref DOI registry records. Titles and author lists are checked against the requested works. MRW is contextual literature; no human-capital-augmented model is estimated.', ''], []
    expected = ['A Contribution to the Theory of Economic Growth', 'Technical Change and the Aggregate Production Function',
                'A Contribution to the Empirics of Economic Growth', 'Growth is Good for the Poor',
                'Growth, Inequality and Poverty', 'The effects of location and sectoral components of economic growth on poverty',
                'The Next Generation of the Penn World Table']
    for i, (doi, title) in enumerate(zip(DOIS, expected)):
        record = json.loads((config['paths']['metadata'] / ('doi_' + doi.replace('/', '_').replace(':', '_') + '.json')).read_text())['message']
        actual = record['title'][0]
        normalize = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
        if normalize(title) not in normalize(actual) or normalize(record['DOI']) != normalize(doi):
            raise ValueError(f'Unexpected DOI/title: {doi}: {actual}')
        authors = [' '.join([a.get('given', ''), a['family']]).strip() for a in record['author']]
        year = record.get('published', record.get('issued'))['date-parts'][0][0]
        journal = record['container-title'][0]
        volume, issue, pages = record.get('volume', ''), record.get('issue', ''), record.get('page', '')
        lines.append(f"- {'; '.join(authors)} ({year}). {actual}. *{journal}*, {volume}({issue}), {pages}. [DOI](https://doi.org/{doi}).")
        bib_authors = ' and '.join([a['family'] + ', ' + a.get('given', '') for a in record['author']])
        bib.append(f'@article{{ref{i+1},\n  author = {{{bib_authors}}},\n  title = {{{actual}}},\n  journal = {{{journal}}},\n  year = {{{year}}},\n  volume = {{{volume}}},\n  number = {{{issue}}},\n  pages = {{{pages.replace("-", "--")}}},\n  doi = {{{doi}}}\n}}')
    (folder / 'BIBLIOGRAPHY.md').write_text('\n'.join(lines) + '\n')
    (folder / 'references.bib').write_text('\n\n'.join(bib) + '\n')

def write_reports(frame, coverage, periods, calibration, steady, scenarios, growth, regression, config):
    folder = config['paths']['outputs'] / 'reports'
    methodology_template = Path(__file__).resolve().parents[1] / 'references' / 'methodology_template.md'
    (folder / 'METHODOLOGY.md').write_text(methodology_template.read_text())
    coeff = regression['coefficients']
    slope = coeff.query("specification == 'Baseline OLS' and term == 'income_growth'").iloc[0]
    intercept = coeff.query("specification == 'Baseline OLS' and term == 'const'").iloc[0]
    sample = regression['sample']
    full = periods.iloc[-1]
    base = calibration.iloc[0]
    ss = steady.iloc[0]
    international_definition = json.loads((config['paths']['metadata'] / 'wdi_definition_SI.POV.DDAY.json').read_text())[1][0]['name']
    tfp_comparison = growth[['tfp', 'dlog_rtfpna']].dropna()
    compare_corr = tfp_comparison.corr().iloc[0, 1]
    level_sample = frame.loc[frame.year.between(int(sample.year.min()) - 1, int(sample.year.max()))].dropna(subset=['poverty_national', 'gdp_pc'])
    first, last = level_sample.iloc[0], level_sample.iloc[-1]
    p_change = last.poverty_national - first.poverty_national
    relative_change = 100 * (last.poverty_national / first.poverty_national - 1)
    reject = slope.p_one_sided_negative < .05
    audit = {
        'growth_reconciliation_max_abs_error': float((growth[['capital', 'labour', 'tfp']].sum(axis=1, min_count=3) - growth.gdp_growth).abs().max()),
        'baseline_poverty_elasticity': float(slope.coefficient), 'two_sided_p': float(slope.p_two_sided),
        'one_sided_p_negative': float(slope.p_one_sided_negative), 'regression_n': int(slope.n),
        'regression_first_growth_year': int(slope.first_growth_year), 'regression_last_growth_year': int(slope.last_growth_year),
        'gdp_log_growth_pct': float(full.gdp_growth), 'capital_contribution_log_pp': float(full.capital),
        'labour_contribution_log_pp': float(full.labour), 'tfp_contribution_log_pp': float(full.tfp),
        'tfp_correlation': float(compare_corr), 'figures': len(list((config['paths']['outputs'] / 'figures').rglob('*.png'))),
    }
    json_write(folder / 'empirical_results.json', audit)
    data_report = f'''# Data availability and quality

## Verified sources and vintages

PWT **11.0**, published 7 October 2025, covers 1950–2023 across 185 countries. The exact Dataverse catalog version and workbook hash verification are saved in `data/metadata/pwt_verification.json`. [Official PWT landing page](https://www.rug.nl/ggdc/productivity/pwt/) and [dataset DOI](https://doi.org/10.34894/FABVLR).

WDI API source 2 supplies all five WDI series. `wdi_vintages.json` records its last-updated date; `download_manifest.json` and adjacent provenance files record URLs, retrieval/registration timestamps, sizes and SHA-256. Raw bytes are preserved. The annual WDI international series originates in the [Poverty and Inequality Platform](https://pip.worldbank.org/); its verified current definition is **{international_definition}**. No series from older PPP vintages is spliced into it.

## Coverage, including missing observations

{markdown_table(coverage)}

Missing years through the configured terminal year include unreleased observations; they are not estimates. `missing_data_by_year.csv` contains cell-level missingness flags. Schemas, country codes, one-to-one year keys, positive logged levels and fractional PWT shares are validated. Duplicate keys are rejected. No poverty observations are interpolated, forward-filled or extrapolated.

## Final analytical samples

- Descriptive history begins {config['historical_start']}; each plot uses its own observed endpoints.
- Growth accounting: {int(growth.year.min())}–{int(growth.year.max())}; {int(full.observations)} annual end-year observations. The first growth observation uses the preceding year's raw level when available.
- Calibration: {int(base.first_year)}–{int(base.last_year)}, {int(base.observations)} common complete annual observations.
- National poverty baseline: {int(first.year)}–{int(last.year)} level observations; growth endpoints {int(slope.first_growth_year)}–{int(slope.last_growth_year)}, N={int(slope.n)}. Exact retained years appear in `regression_sample.csv` and the coefficient table.

## Poverty definition and reference-period audit

National poverty uses the BPS cost-of-basic-needs approach, including a food requirement equivalent to 2,100 kcal/person/day and essential non-food needs. Lines vary geographically and are updated; a consistent method does not mean a fixed nominal line. WDI rates are rounded to one decimal, which limits precision of log changes.

The baseline starts at **2006 level data** to retain March-to-March comparisons; pre-2006 data remain in descriptive outputs. [BPS's 2007 release](https://www.bps.go.id/assets/pressrelease/2007/07/02/622/bulan-maret-2007-jumlah-penduduk-miskin-indonesia-37-17-juta.html) identifies March 2006 and March 2007 explicitly. The [BPS historical table](https://www.bps.go.id/en/statistics-table/1/MTQ5NCMx/jumlah%20penduduk-miskin-persentase-penduduk-miskin-dan-garis-kemiskinan-1970-2017.%20html) distinguishes March and September. [BPS's March 2025 release](https://www.bps.go.id/en/news/2025/07/25/731/tingkat-kemiskinan-kembali-) reports 8.47%, matching WDI's rounded 8.5 rather than September 2024's 8.57%. See `poverty_reference_audit.csv` for the explicit sample rule and per-year checks.

This timing restriction is prespecified for comparability, not selected by regression significance. Household-survey redesigns and the 2011 expansion of survey frequency can still affect comparability. GDP per capita is a full-calendar-year flow while poverty is measured in March: same-year OLS has a timing mismatch, including the pandemic observation, and cannot establish a contemporaneous causal response. The international robustness series uses a consistent 2021 PPP threshold within a single WDI/PIP vintage; WDI does not fully expose survey-round and comparability-spell metadata, so that check is exploratory rather than certified survey-harmonized.

## Acquisition limitations and manual instructions

Automatic collection uses Requests with retries and immutable local caching. If an official PWT object-storage redirect is inaccessible, the workbook may be obtained from a documented mirror **only after matching the publisher's SHA-1**. Hash mismatches stop analysis. The workbook's own Legend provides authoritative variable definitions. Optional PDFs and BPS pages may be inaccessible; see `acquisition_status.json` for actual failures.

Manual PWT: open the official landing page, choose Excel, save the complete workbook as `data/raw/pwt110.xlsx`; obtain the user guide and What is New using the official links, saving them under `data/metadata/`. Save the publisher catalog from `https://dataverse.nl/api/datasets/:persistentId/?persistentId=doi:10.34894/FABVLR` as `pwt_dataverse_catalog.json`; never edit the workbook. Manual WDI: open each exact API URL in `src/data_collection.py`, save the JSON under its specified filename, including the indicator-definition responses. For BPS, open the cited releases or historical table and retain the relevant download plus its URL and date. The baseline never mixes September observations with March observations. Run `python main.py --offline` after caching inputs.
'''
    (folder / 'DATA_AVAILABILITY.md').write_text(data_report)
    robust = coeff.query("term == 'income_growth'")[['specification', 'coefficient', 'std_error', 'ci_lower', 'ci_upper', 'p_two_sided', 'n']]
    findings = f'''# Empirical findings: Indonesia

All numbers in this report are generated by the executed Python pipeline from cached historical observations. They are associations and accounting decompositions, not identified policy effects.

## Historical growth accounting

With constant α={base.alpha:.4f}, average annual log GDP growth over {growth.year.min()}–{growth.year.max()} was **{full.gdp_growth:.3f}%**. Capital accumulation contributed **{full.capital:.3f} log percentage points**, labour **{full.labour:.3f}**, and the residual **{full.tfp:.3f}**. Capital's share of average log growth is {100 * full.capital / full.gdp_growth:.1f}%. Annual contributions reconcile within {audit['growth_reconciliation_max_abs_error']:.2e} in decimal log units.

{markdown_table(periods)}

Period assignment uses the growth observation's end-year: e.g. 1997 means 1996→1997. The 1970 observation uses 1969 levels, so there can be 54 observations in 1970–2023. The crisis decomposition includes negative residual contributions rather than truncating them. These are arithmetic averages of annual log changes; they are not arithmetic percentage growth rates or causal contributions.

The stock/employment residual and published PWT TFP log growth have correlation **{compare_corr:.3f}** across {len(tfp_comparison)} matched years. Published PWT productivity uses capital services and labour-quality adjustments; our required specification uses the physical stock and employment counts, with a constant share. Human capital (`hc`) is collected and described but not added as a separate model. The residual includes human capital, hours, capacity utilization, institutions, reallocation and measurement error, as well as technical change.

## Calibration and steady state

{markdown_table(calibration)}

Baseline uses the recovery and sustained-growth period 2000–2019, avoiding the Asian crisis and pandemic in parameter estimation. The listed alternatives include industrialization, the late pre-pandemic decade and 2000–2023; α=1/3 is a separate sensitivity. All use common complete years and recompute the technology residual using the chosen α. National savings and domestic investment differ in an open economy; the model's s is calibrated to investment.

{markdown_table(steady)}

Baseline k*={ss.k_star:.3f}, y*={ss.y_star:.3f}, c*={ss.c_star:.3f} in normalized theoretical units, with local convergence half-life {ss.half_life_years:.2f} years. These are not rupiah values, empirical gaps or welfare-optimal targets. The production coefficient is normalized to one and initial k is {config['simulation']['initial_fraction_of_baseline_steady_state']}×baseline k*.

## Conditional 50-year scenarios

{markdown_table(scenarios[['scenario', 'k_star', 'y_star', 'c_star', 'terminal_worker_output_index', 'long_run_output_per_worker_growth']])}

All scenarios share initial k, A(0)=1 and the same α. Higher investment raises steady-state effective-worker capital and output; it initially reduces the consumption share. Its worker-output growth effect is transitional. A higher g lowers steady-state capital per effective worker through effective-labour dilution but raises long-run output growth per actual worker. The long-run worker-output log growth rate is g={100 * base.g:.3f}% in the baseline. This is a conditional theoretical exercise, **not a forecast**. Calibration of a single constant residual growth rate does not guarantee future innovation or sustainability.

## Growth and poverty regression

The baseline uses N={int(slope.n)} annual changes ending {int(slope.first_growth_year)}–{int(slope.last_growth_year)}. Estimated equation (decimal log differences):

Δln(P) = {intercept.coefficient:.5f} + ({slope.coefficient:.5f}) Δln(real GDP per capita) + ε.

The estimated elasticity is **{slope.coefficient:.3f}** (SE {slope.std_error:.3f}; t={slope.t_statistic:.3f}; conventional two-sided p={slope.p_two_sided:.4f}; 95% CI [{slope.ci_lower:.3f}, {slope.ci_upper:.3f}]). R²={slope.r_squared:.3f}, adjusted R²={slope.adjusted_r_squared:.3f}, F={slope.f_statistic:.3f}. For H₀: β₁=0 against H₁: β₁<0, the one-sided p-value is {slope.p_one_sided_negative:.4f}: **{'reject' if reject else 'do not reject'} H₀ at 5%** under conventional OLS inference. HC3 and HAC uncertainty should also be consulted.

A 1% increase in real GDP per capita is associated with approximately **{slope.coefficient:.3f}% relative change** in national poverty, holding the intercept interpretation fixed. The exact fitted marginal relative change for a 1% income change is {100 * ((1.01 ** slope.coefficient) - 1):.3f}%. At poverty=10%, the local approximation is a {0.1 * slope.coefficient:.3f} percentage-point poverty change, not {slope.coefficient:.3f} percentage points. The intercept captures average changes not explained by GDP growth; it is not a structural policy effect.

Across the level sample, national poverty changed from {first.poverty_national:.1f}% in {int(first.year)} to {last.poverty_national:.1f}% in {int(last.year)}: {p_change:.1f} percentage points, or {relative_change:.1f}% relative to the initial poverty rate. Real GDP per capita increased {100 * (last.gdp_pc / first.gdp_pc - 1):.1f}% over those endpoints.

## Diagnostics and robustness

{markdown_table(regression['diagnostics'])}

ADF non-rejection is not proof of nonstationarity; these samples have low power. Differencing reduces trend-driven association but cannot eliminate omitted variables or simultaneity. HAC uses Bartlett weights, {regression['hac_lags']} lags from floor[4(N/100)^(2/9)], finite-sample covariance correction and t reference inference. HC3 protects against heteroskedasticity and high leverage. Jarque–Bera is omitted when fewer than 20 observations; Durbin–Watson has no standalone p-value here.

{markdown_table(robust)}

The full national-sample coefficient is unchanged by covariance estimators; standard errors and confidence intervals change. Subsample coefficients reflect prespecified observation exclusions, never selective removal for significance. The international measure uses {international_definition}; it is a different poverty concept and may yield a different association. In this WDI/PIP vintage its trend can differ from national poverty because thresholds, welfare deflation and distributional changes differ.

The executed results require caution: HC3's 95% interval includes zero, as do both prespecified national subsample intervals. The conventional negative association is therefore **not robustly statistically significant across uncertainty estimators and samples**. The HAC interval excludes zero in this run, but its smaller standard error does not resolve the high-leverage sensitivity exposed by HC3. The international-line elasticity also has an interval spanning zero. A negative point estimate alone is not evidence of a stable, precisely estimated policy relationship.

Cook's distance screening flags years: {', '.join(sample.loc[sample.influential_4_over_n, 'year'].astype(str)) or 'none'}. All are retained in the baseline. See `regression_influence` and the residual charts. Additional unavailable checks: {'; '.join(regression['status']) or 'none'}.

## Interpretation, literature and limits

Solow (1956, 1957) motivates capital dilution, diminishing returns and residual accounting. Mankiw, Romer and Weil (1992) motivates attention to human capital, without introducing an augmented model here. Dollar and Kraay (2002) examine average incomes of the poorest quintile; that finding is not automatically a national-headcount elasticity. Ravallion (2001) explains why average growth–poverty relations conceal distributional variation. Suryahadi, Suryadarma and Sumarto (2009) establishes the importance of location and sectors in Indonesia. Their specifications and periods differ from this simple national OLS; our coefficient does not replicate their estimates. See the verified bibliography for publication details and DOI links.

Sustained development is consistent with productive investment and effective labour productivity growth; the accounting exercise alone does not identify which policy creates either. Poverty reduction also depends on inequality, employment quality, prices, social protection, regional and sectoral composition, and structural changes omitted from this regression. Aggregate GDP is not household survey consumption. Short samples, rounded poverty observations, same-year GDP/March survey timing, possible survey-design changes, crisis influence, residual autocorrelation and endogeneity limit inference. Model quantities cannot assess environmental sustainability, welfare optimality or distributional mechanisms. Policy discussion should remain conditional: investment quality and access to productive jobs and public services merit attention, but this analysis does not estimate their causal effects.
'''
    (folder / 'EMPIRICAL_FINDINGS.md').write_text(findings)
    slides = f'''# Seven-slide empirical presentation (about 9 minutes)

## 1. Questions, data and method — 1:00

**Message:** What explains growth, and how is growth associated with poverty reduction? Use PWT 11.0 and WDI/BPS/PIP; two models only: standard Solow and log-difference OLS. Show `descriptive/real_gdp_presentation.png` or `tables/data_coverage.csv`.

**Speaker notes:** Growth accounting covers {growth.year.min()}–{growth.year.max()}; national poverty changes cover {int(slope.first_growth_year)}–{int(slope.last_growth_year)}. March consistency restricts baseline level data to 2006 onward. A year of poverty is not an annual household-income average. No interpolation and no causal claims.

## 2. Solow model — 1:15

Y=K^α(AL)^(1−α), k=K/(AL), y=k^α; k̇=s k^α−(n+g+δ)k. Show `solow/steady_state_presentation.png` and the baseline row of `tables/parameter_calibration.csv`.

**Notation:** Y output, K capital, L employed persons, A labour-augmenting technology; α capital share; s investment/GDP; n employment log growth; g technology log growth; δ depreciation. Baseline α={base.alpha:.3f}, s={base.s:.3f}, n={base.n:.3f}, g={base.g:.3f}, δ={base.delta:.3f}.

**Speaker notes:** s uses investment, not national savings. Parameters are 2000–2019 averages; g derives from the residual. This residual includes many influences beyond innovation.

## 3. Historical decomposition — 1:20

ΔlnY=αΔlnK+(1−α)ΔlnL+ΔlnZ, where Z=A^(1−α). Show `solow/period_growth_decomposition_presentation.png` and `tables/historical_growth_decomposition.csv`.

**Speaker notes:** Average log growth {full.gdp_growth:.2f}% equals capital {full.capital:.2f} + labour {full.labour:.2f} + residual {full.tfp:.2f} log pp. Mention the financial crisis and pandemic negative contributions. Observations are assigned by end-year, so the first period includes 1969→1970. Contributions reconcile numerically.

## 4. Steady state and scenarios — 1:20

k*=[s/(n+g+δ)]^[1/(1−α)], y*=(k*)^α, c*=(1−s)y*. Show `solow/scenario_comparison_presentation.png` or `solow/worker_output_presentation.png`.

**Speaker notes:** Baseline k*={ss.k_star:.2f} is in model units. Each scenario starts at the same half-baseline k*. Investment ±5 pp changes levels and transition growth; g±1 pp changes long-run output-per-worker growth. Higher g may lower k per effective worker while raising worker output. Conditional scenarios are not forecasts.

## 5. Growth–poverty OLS — 1:10

ΔlnPₜ=β₀+β₁Δlnyₜ+εₜ. Here P is national headcount (%) and y is real GDP per capita; it differs from Solow's effective-worker y. Show `poverty/growth_poverty_regression_presentation.png`.

**Speaker notes:** β₁={slope.coefficient:.3f}, N={int(slope.n)}. A 1% income increase is associated with approximately {slope.coefficient:.3f}% relative poverty change. Relative percent differs from percentage points. The national line is not the international $3.00 PPP line.

## 6. Results, uncertainty and robustness — 1:20

Show `poverty/robustness_coefficients_presentation.png` and `tables/regression_academic.csv`. Baseline 95% CI [{slope.ci_lower:.2f}, {slope.ci_upper:.2f}], two-sided p={slope.p_two_sided:.3f}; directional p={slope.p_one_sided_negative:.3f}; R²={slope.r_squared:.2f}.

**Speaker notes:** {'Reject' if reject else 'Do not reject'} the negative-direction null at 5% with conventional OLS uncertainty. Describe actual HC3/HAC and subsample intervals shown on the chart, including any loss of significance. Small samples limit diagnostic power. Influential observations stay in the baseline. National and international poverty measure different things.

## 7. Conclusions and policy discussion — 1:00

Show `poverty/indexed_income_poverty_presentation.png`. Capital contributed {100 * full.capital / full.gdp_growth:.1f}% of average log growth; the national elasticity is {slope.coefficient:.2f} with the uncertainty above.

**Speaker notes:** Productive investment supports levels; sustained worker-output growth requires sustained effective productivity gains in the model. Inclusive development also depends on distribution, jobs and social protection. The two models cannot rank policies causally or establish environmental sustainability. Close with the sample and measurement limitations. Cite Solow; Dollar and Kraay; Ravallion; Suryahadi et al.; PWT authors in slide footnotes, with full bibliography available.
'''
    (folder / 'PRESENTATION_SUMMARY.md').write_text(slides)
    bibliography(config)
