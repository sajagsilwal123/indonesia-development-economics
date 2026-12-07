# Seven-slide empirical presentation (about 9 minutes)

## 1. Questions, data and method — 1:00

**Message:** What explains growth, and how is growth associated with poverty reduction? Use PWT 11.0 and WDI/BPS/PIP; two models only: standard Solow and log-difference OLS. Show `descriptive/real_gdp_presentation.png` or `tables/data_coverage.csv`.

**Speaker notes:** Growth accounting covers 1970–2023; national poverty changes cover 2007–2025. March consistency restricts baseline level data to 2006 onward. A year of poverty is not an annual household-income average. No interpolation and no causal claims.

## 2. Solow model — 1:15

Y=K^α(AL)^(1−α), k=K/(AL), y=k^α; k̇=s k^α−(n+g+δ)k. Show `solow/steady_state_presentation.png` and the baseline row of `tables/parameter_calibration.csv`.

**Notation:** Y output, K capital, L employed persons, A labour-augmenting technology; α capital share; s investment/GDP; n employment log growth; g technology log growth; δ depreciation. Baseline α=0.492, s=0.295, n=0.020, g=0.028, δ=0.039.

**Speaker notes:** s uses investment, not national savings. Parameters are 2000–2019 averages; g derives from the residual. This residual includes many influences beyond innovation.

## 3. Historical decomposition — 1:20

ΔlnY=αΔlnK+(1−α)ΔlnL+ΔlnZ, where Z=A^(1−α). Show `solow/period_growth_decomposition_presentation.png` and `tables/historical_growth_decomposition.csv`.

**Speaker notes:** Average log growth 5.47% equals capital 3.19 + labour 1.32 + residual 0.96 log pp. Mention the financial crisis and pandemic negative contributions. Observations are assigned by end-year, so the first period includes 1969→1970. Contributions reconcile numerically.

## 4. Steady state and scenarios — 1:20

k*=[s/(n+g+δ)]^[1/(1−α)], y*=(k*)^α, c*=(1−s)y*. Show `solow/scenario_comparison_presentation.png` or `solow/worker_output_presentation.png`.

**Speaker notes:** Baseline k*=11.04 is in model units. Each scenario starts at the same half-baseline k*. Investment ±5 pp changes levels and transition growth; g±1 pp changes long-run output-per-worker growth. Higher g may lower k per effective worker while raising worker output. Conditional scenarios are not forecasts.

## 5. Growth–poverty OLS — 1:10

ΔlnPₜ=β₀+β₁Δlnyₜ+εₜ. Here P is national headcount (%) and y is real GDP per capita; it differs from Solow's effective-worker y. Show `poverty/growth_poverty_regression_presentation.png`.

**Speaker notes:** β₁=-1.409, N=19. A 1% income increase is associated with approximately -1.409% relative poverty change. Relative percent differs from percentage points. The national line is not the international $3.00 PPP line.

## 6. Results, uncertainty and robustness — 1:20

Show `poverty/robustness_coefficients_presentation.png` and `tables/regression_academic.csv`. Baseline 95% CI [-2.19, -0.63], two-sided p=0.001; directional p=0.001; R²=0.46.

**Speaker notes:** Reject the negative-direction null at 5% with conventional OLS uncertainty. Describe actual HC3/HAC and subsample intervals shown on the chart, including any loss of significance. Small samples limit diagnostic power. Influential observations stay in the baseline. National and international poverty measure different things.

## 7. Conclusions and policy discussion — 1:00

Show `poverty/indexed_income_poverty_presentation.png`. Capital contributed 58.3% of average log growth; the national elasticity is -1.41 with the uncertainty above.

**Speaker notes:** Productive investment supports levels; sustained worker-output growth requires sustained effective productivity gains in the model. Inclusive development also depends on distribution, jobs and social protection. The two models cannot rank policies causally or establish environmental sustainability. Close with the sample and measurement limitations. Cite Solow; Dollar and Kraay; Ravallion; Suryahadi et al.; PWT authors in slide footnotes, with full bibliography available.
