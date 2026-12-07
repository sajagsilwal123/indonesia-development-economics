# Methodology and mathematical audit

## Scope and units

Only the standard Solow model and growth–poverty OLS are implemented. Historical decomposition is a production-function accounting identity within the Solow framework, not an additional estimated economic model. No causal identification is claimed.

PWT 11.0 `rgdpna` is real GDP at constant 2021 national prices in millions of 2021 US dollars; `rnna` is the corresponding capital stock. `emp` and `pop` are millions of employed persons and persons. Thus K/L and Y/pop cancel the million scale and are dollars per person. `labsh` is the labour compensation share of GDP at current national prices; `delta` is the average depreciation rate of the capital stock, both fractions. `rtfpna` is a productivity index, 2021=1; `hc` is the schooling/returns-based human capital index. The original official Legend and selected data dictionary are preserved. WDI GDP per capita is in constant 2015 US dollars; it is never spliced into PWT levels. WDI savings/investment are percent of GDP, converted by division by 100. Poverty is a headcount percent; the percent scaling cancels in log differences.

## Calendar-aware preprocessing

Rows are keyed by IDN and integer year. Duplicate keys are errors. Each growth observation at t requires positive observed levels at t and t−1 and an exact one-year gap. No interpolation, carry-forward, annualization across gaps or estimated missing observations is permitted. All years remain in the cleaned annual panel so missing values are visible. Differences precede any regression exclusion. The configured poverty-start year denotes a level-data boundary; the first possible growth endpoint is the following year.

Historical decomposition assigns each annual change to its **end-year**. Hence the 1970–1982 period contains 1969→1970 through 1981→1982 if raw 1969 data exist. This convention assigns all crisis changes unambiguously and permits up to 54 annual changes in 1970–2023. Means are arithmetic means of annual logarithmic changes. Multiply by 100 to report log percent and additive log percentage-point contributions. An arithmetic annual growth rate would instead be 100[exp(ΔlnY)−1] and is not used in the identity.

## Solow framework and growth accounting

Assume constant returns to scale and a constant capital share 0<α<1:

\[
Y=K^\alpha(AL)^{1-\alpha}=ZK^\alpha L^{1-\alpha},\qquad Z=A^{1-\alpha}.
\]

Taking logarithms and first differences with constant α gives exactly:

\[
\Delta\ln Y=\alpha\Delta\ln K+(1-\alpha)\Delta\ln L+\Delta\ln Z.
\]

Define the residual by subtraction. The program verifies the identity to 10⁻¹² in decimal log units, both annually and in exported period means. Labour-augmenting technology growth is ΔlnA=ΔlnZ/(1−α). The residual is not pure innovation: labour quality, hours, utilization, allocation, institutions and measurement errors enter it. Human capital is downloaded and described but does not add a third model or augment the required production function. PWT's `rtfpna` uses a different input concept, including capital services and quality-adjusted labour, so its growth is compared, not equated, with the stock/employment residual.

## Calibration

The baseline period 2000–2019 represents recovery and sustained growth between the Asian financial crisis and COVID-19. Take the intersection of complete years for GDP and capital growth, employment growth, labour share, investment share and depreciation. α=mean(1−labsh); s=mean(gross capital formation/GDP); n=mean(Δln employment); δ=mean(PWT depreciation); g=mean(residual)/(1−α). The investment share is a current-price national-accounts ratio; mapping it into the one-good model abstracts from relative investment-price changes. n and g are continuous growth rates estimated using logs. The annual PWT depreciation fraction is used as the continuous model rate, a documented small-rate approximation; no claim of exact discrete-to-continuous depreciation equivalence is made. National savings is reported separately; Indonesia's open economy need not have savings equal domestic investment. This calibration approximates the model's financing/resource share with domestic investment, not a closed-economy identity in the observed data.

Alternative calibration windows are 1983–1996, 2010–2019 and 2000–2023. A separate α=1/3 sensitivity recomputes g with that α. Sensitivity windows are not chosen by preferred outcomes. Baseline growth accounting applies the same baseline α to the entire historical sample; the sensitivity table uses 1/3 throughout.

## Steady state and continuous-time simulation

Let k=K/(AL), y=Y/(AL), capital accumulation K̇=sY−δK, L̇/L=n and Ȧ/A=g. Differentiating k yields

\[
\dot k=s k^\alpha-(n+g+\delta)k.
\]

For 0<s<1, 0<α<1 and b=n+g+δ>0, a unique **positive** steady state is

\[
k^*=(s/b)^{1/(1-\alpha)},\quad y^*=(k^*)^\alpha,\quad c^*=(1-s)y^*.
\]

There is also a zero-capital boundary equilibrium. Analysis and simulations start strictly above zero. Local convergence speed at the positive equilibrium is λ=(1−α)b, so the local half-life is ln2/λ. An exact numerical benchmark follows by letting v=k^(1−α): v̇=(1−α)(s−bv), giving v(t)=s/b+[v(0)−s/b]exp[−(1−α)bt]. Tests compare `solve_ivp` against this analytical solution.

The 50-year numerical solution uses `scipy.integrate.solve_ivp` with rtol=10⁻¹⁰ and atol=10⁻¹². Initial k is half the baseline k*, identical across six scenarios. The production coefficient and A(0) are one by normalization. Consequently model k, y and c cannot be read as observed rupiah amounts or estimated gaps from equilibrium. The scenarios change s by ±0.05, g by ±0.01 or δ by +0.01; changes are percentage points in decimal annual rates. Parameters must remain economically valid, or execution stops.

Output per actual worker is Y/L=A(t)k(t)^α with A(t)=exp(gt). At the effective-worker steady state, long-run output-per-worker log growth equals g. Investment changes steady-state levels and transitional growth, not that long-run rate. Higher g can reduce k* per effective worker while increasing long-run worker-output growth. Lower consumption share after an investment increase and later consumption levels must be distinguished. All simulations are conditional theoretical scenarios, not forecasts or welfare-optimal policy prescriptions.

## National poverty sample and regression

Use a consistent BPS national cost-of-basic-needs definition, with poverty lines varying geographically and over time. To preserve survey timing, national baseline levels start in 2006 (March); earlier observations remain descriptive. WDI annual points match March BPS releases to their one-decimal rounding. The audit checks those reference rates rather than substituting them into the regression. The 2011 survey-frequency change and broader survey redesigns remain limitations; a common reference month does not guarantee perfect survey comparability.

Only strictly positive consecutive annual levels enter:

\[
p_t=\ln(P_t/P_{t-1}),\quad x_t=\ln(y_t/y_{t-1}),\quad p_t=\beta_0+\beta_1x_t+\varepsilon_t.
\]

Here y is **real GDP per capita**, not Solow's output per effective worker. Estimate β=(X′X)⁻¹X′p using Statsmodels OLS with an intercept. The national estimate is a headcount-growth association, not the elasticity of incomes of the poorest quintile in Dollar and Kraay (2002). Rounded headcounts introduce measurement error. GDP covers a calendar year while March poverty predates much of that year's activity, weakening causal timing interpretations.

Report conventional SE, t tests, two-sided p-values, 95% CIs, R², adjusted R², F and F p-value, N and exact growth years. Test H₀:β₁=0 versus H₁:β₁<0 at 5% using p₋=F_t(t̂; N−2). For negative estimates this equals half the two-sided p; for positive estimates it equals one minus half. No sign or significance is assumed. If β₁=b, a 1% income increase is associated with approximately b% **relative** poverty change; exact marginal change is 100[(1.01)^b−1]%. At poverty P percentage points, the local headcount change is P·b/100 pp for a 1% income change. This does not transform association into causation.

## Diagnostics and robustness

ADF tests use a constant and AIC selection from at most two lags. They use the longest contiguous observed run, require at least 12 observations and skip constant series. The level tests take logs. Non-rejection does not prove a unit root, especially with few observations and crisis breaks. These tests are descriptive checks, not data-driven selection of another model.

Breusch–Pagan LM (and its F analogue in notes) assesses heteroskedasticity when N≥10. Durbin–Watson is descriptive. Breusch–Godfrey LM with one annual lag requires contiguous time observations and N≥12. Jarque–Bera is reported only with N≥20; otherwise normality testing is marked unavailable. All short-sample inference requires caution. Residual versus fitted/time plots, histogram, normal Q–Q, Cook's distance and leverage inspect fit and influence. Cook's D>4/N is a screening flag, not an automatic deletion rule.

HC3 is a heteroskedasticity- and leverage-adjusted covariance check. HAC/Newey–West uses Bartlett weights, finite-sample correction, L=max[1,floor(4(N/100)^(2/9))] lags and t reference inference. HAC requires contiguous annual regression observations; the software refuses to interpret adjacent retained rows as calendar lags across gaps. Robust covariances change uncertainty, not OLS coefficients. With small samples neither guarantees correct inference.

Prespecified OLS subsamples end at 2019 or exclude growth endpoints 2020 and 2021. Differences are formed before exclusions, so 2022 remains the 2021→2022 change. An international $3.00/day (2021 PPP) measure from WDI/PIP is estimated over the same allowed level-data window if there are at least eight valid differences. It is not spliced with older PPP editions; within-vintage survey comparability is imperfectly exposed by WDI and that check is explicitly exploratory. Missing/insufficient specifications are reported rather than imputed.

## Interpretation and reproducibility limitations

OLS omits inequality, labour-market composition, food and non-food prices, welfare programmes, sectoral and regional composition and policy changes. GDP per capita differs from survey mean consumption. Reverse causality, simultaneous shocks, survey timing, rounded poverty and measurement errors preclude causal claims. Capital elasticities inferred from factor shares assume a competitive Cobb–Douglas approximation. National-account revisions and PWT imputations are inherited source limitations. Neither model establishes environmental sustainability, distributional mechanisms or policy optimality.

Immutable downloads, original workbook/JSON, publisher checksum verification, exact WDI metadata, retrieval timestamps, cleaned CSV, deterministic analysis, pinned versions and cached offline execution make this particular vintage reproducible. New releases should be acquired into a new cache with an explicitly reviewed survey audit, rather than silently overwriting the original. The project does not silently substitute synthetic observations. Small fixtures in automated tests validate mathematics only and never enter empirical outputs.
