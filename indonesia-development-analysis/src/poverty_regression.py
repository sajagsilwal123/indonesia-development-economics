"""Log-difference OLS, inference, diagnostics, and prespecified robustness."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t as student_t
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.diagnostic import het_breuschpagan, acorr_breusch_godfrey
from statsmodels.stats.stattools import durbin_watson, jarque_bera

def regression_sample(frame, start=2000, end=2026, poverty='poverty_national'):
    """Both level endpoints must lie within the requested level-data period.

    Differences are computed before any regression exclusions. Missing years
    therefore cannot accidentally become multi-year changes.
    """
    from .preprocessing import log_growth
    selected = frame.loc[frame.year.between(start, end)].copy().sort_values('year')
    selected['poverty_growth'] = log_growth(selected, poverty)
    selected['income_growth'] = log_growth(selected, 'gdp_pc')
    sample = selected.dropna(subset=['poverty_growth', 'income_growth']).copy()
    if len(sample) < 8:
        raise ValueError(f'Insufficient comparable consecutive observations for {poverty}: {len(sample)}')
    return sample

def fit(sample, covariance='nonrobust', maxlags=None):
    x = sm.add_constant(sample[['income_growth']], has_constant='add')
    if np.linalg.matrix_rank(x) < 2:
        raise ValueError('GDP growth has no identifying variation')
    model = sm.OLS(sample.poverty_growth, x, missing='raise')
    if covariance == 'HAC':
        if not sample.year.diff().dropna().eq(1).all():
            raise ValueError('HAC time ordering requires contiguous annual regression observations')
        result = model.fit(cov_type='HAC', cov_kwds={'maxlags': maxlags, 'use_correction': True}, use_t=True)
    else:
        result = model.fit(cov_type=covariance, use_t=True)
    return result

def coefficient_table(result, label, sample, hac_lags=None):
    ci = result.conf_int()
    rows = []
    for term in result.params.index:
        t_value = float(result.tvalues[term])
        rows.append({'specification': label, 'term': term, 'coefficient': float(result.params[term]),
                     'std_error': float(result.bse[term]), 't_statistic': t_value,
                     'p_two_sided': float(result.pvalues[term]),
                     'p_one_sided_negative': float(student_t.cdf(t_value, result.df_resid)),
                     'ci_lower': float(ci.loc[term, 0]), 'ci_upper': float(ci.loc[term, 1]),
                     'r_squared': float(result.rsquared), 'adjusted_r_squared': float(result.rsquared_adj),
                     'f_statistic': float(result.fvalue), 'f_pvalue': float(result.f_pvalue),
                     'n': int(result.nobs), 'first_growth_year': int(sample.year.min()),
                     'last_growth_year': int(sample.year.max()),
                     'growth_years': ','.join(sample.year.astype(str)),
                     'covariance': result.cov_type, 'hac_lags': hac_lags})
    return pd.DataFrame(rows)

def diagnostics(result, sample):
    rows = []
    def add(test, statistic=np.nan, p_value=np.nan, details=''):
        rows.append({'test': test, 'statistic': float(statistic), 'p_value': float(p_value), 'details': details})
    contiguous = sample.year.diff().dropna().eq(1).all()
    # Test levels on their longest contiguous observed run, avoiding any imputation.
    for col in ['poverty_national', 'gdp_pc', 'poverty_growth', 'income_growth']:
        values = sample[['year', col]].dropna().copy()
        values['block'] = values.year.diff().ne(1).cumsum()
        runs = [block for _, block in values.groupby('block')]
        values = max(runs, key=len)[col] if runs else pd.Series(dtype=float)
        maxlag = min(2, max(0, len(values) // 2 - 3))
        if len(values) >= 12 and values.std() > 0:
            series = np.log(values) if col in ['poverty_national', 'gdp_pc'] else values
            test = adfuller(series, maxlag=maxlag, regression='c', autolag='AIC')
            add('ADF: ' + col, test[0], test[1],
                f'Constant; AIC up to {maxlag} lags; selected={test[2]}; effective N={test[3]}; low small-sample power.')
        else:
            add('ADF: ' + col, details='Not run: fewer than 12 contiguous observations or constant series.')
    if len(sample) >= 10:
        lm, lm_p, f, f_p = het_breuschpagan(result.resid, result.model.exog)
        add('Breusch–Pagan LM', lm, lm_p, f'F={f:.4f}; F p={f_p:.4g}')
    else:
        add('Breusch–Pagan LM', details='Not run: fewer than 10 observations.')
    add('Durbin–Watson', durbin_watson(result.resid), details='Descriptive; no standalone p-value.' + ('' if contiguous else ' Gaps: adjacent retained observations differ in elapsed time.'))
    if contiguous and len(sample) >= 12:
        lm, lm_p, f, f_p = acorr_breusch_godfrey(result, nlags=1)
        add('Breusch–Godfrey LM(1)', lm, lm_p, f'Annual lag 1; F={f:.4f}; F p={f_p:.4g}')
    else:
        add('Breusch–Godfrey LM(1)', details='Not run: short sample or calendar gaps.')
    if len(sample) >= 20:
        jb, jb_p, skew, kurtosis = jarque_bera(result.resid)
        add('Jarque–Bera', jb, jb_p, f'Skew={skew:.3f}; kurtosis={kurtosis:.3f}; asymptotic test, small-sample caution.')
    else:
        add('Jarque–Bera', details='Not run: fewer than 20 observations.')
    return pd.DataFrame(rows)

def analyse(frame, config):
    sample = regression_sample(frame, max(config['poverty_start'], config['national_poverty_consistent_start']), config['poverty_end'])
    baseline = fit(sample)
    hac_lags = max(1, int(np.floor(4 * (len(sample) / 100) ** (2 / 9))))
    tables = [coefficient_table(baseline, 'Baseline OLS', sample)]
    tables.append(coefficient_table(fit(sample, 'HC3'), 'HC3', sample))
    if sample.year.diff().dropna().eq(1).all():
        tables.append(coefficient_table(fit(sample, 'HAC', hac_lags), 'HAC', sample, hac_lags))
    status = []
    for name, mask in [('Pre-pandemic ≤2019', sample.year.le(2019)),
                       ('Excluding 2020–2021', ~sample.year.isin([2020, 2021]))]:
        sub = sample.loc[mask]
        if len(sub) >= 8:
            tables.append(coefficient_table(fit(sub), name, sub))
        else:
            status.append(f'{name}: unavailable, fewer than eight observations.')
    try:
        international = regression_sample(frame, max(config['poverty_start'], config['national_poverty_consistent_start']), config['poverty_end'], 'poverty_international')
        tables.append(coefficient_table(fit(international), 'International poverty OLS', international))
        international.to_csv(config['paths']['processed'] / 'international_regression_sample.csv', index=False)
    except ValueError as error:
        status.append(str(error))
    influence = baseline.get_influence()
    sample['fitted'] = baseline.fittedvalues
    sample['residual'] = baseline.resid
    sample['cooks_distance'] = influence.cooks_distance[0]
    sample['leverage'] = influence.hat_matrix_diag
    sample['studentized_residual'] = influence.resid_studentized_internal
    sample['influential_4_over_n'] = sample.cooks_distance.gt(4 / len(sample))
    return {'baseline': baseline, 'sample': sample, 'coefficients': pd.concat(tables, ignore_index=True),
            'diagnostics': diagnostics(baseline, sample), 'hac_lags': hac_lags, 'status': status}
