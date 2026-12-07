"""Analytical checks use small explicit fixtures, never empirical substitute data."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from src.common import ROOT, configuration
from src.preprocessing import validate_schema, log_growth, preprocess
from src.growth_accounting import account
from src.solow_model import Parameters, drift, steady_state, simulate, calibrate, scenario_analysis
from src.poverty_regression import regression_sample, fit, coefficient_table, diagnostics
from src.data_collection import verify_pwt, fetch

def test_schema_missing():
    with pytest.raises(ValueError, match='Missing required'):
        validate_schema(pd.DataFrame({'year': [2000]}), ['year', 'output'])

def test_duplicate_years_rejected():
    with pytest.raises(ValueError, match='Duplicate'):
        validate_schema(pd.DataFrame({'year': [2000, 2000]}), ['year'])

def test_year_schema_rejected():
    with pytest.raises(ValueError, match='integers'):
        validate_schema(pd.DataFrame({'year': ['2000']}), ['year'])

def test_growth_exact_log():
    f = pd.DataFrame({'year': [2000, 2001], 'x': [100., 110.]})
    assert log_growth(f, 'x').iloc[1] == pytest.approx(np.log(1.1))

def test_growth_never_bridges_gap():
    f = pd.DataFrame({'year': [2000, 2002, 2003], 'x': [100., 110., 121.]})
    out = log_growth(f, 'x')
    assert np.isnan(out.iloc[1])
    assert out.iloc[2] == pytest.approx(np.log(1.1))

def test_missing_levels_not_filled():
    f = pd.DataFrame({'year': [2000, 2001, 2002, 2003], 'x': [100., np.nan, 110., 121.]})
    assert log_growth(f, 'x').notna().tolist() == [False, False, False, True]

def test_nonpositive_levels_not_logged():
    f = pd.DataFrame({'year': [2000, 2001, 2002], 'x': [100., 0., 110.]})
    assert log_growth(f, 'x').isna().all()

def test_unsorted_growth_rejected():
    with pytest.raises(ValueError, match='ascending'):
        log_growth(pd.DataFrame({'year': [2001, 2000], 'x': [1., 2.]}), 'x')

@pytest.fixture
def parameters():
    return Parameters(alpha=1/3, s=.3, n=.02, g=.01, delta=.05)

@pytest.mark.parametrize('changes', [{'alpha': 0}, {'alpha': 1.1}, {'s': 1}, {'s': -.1},
                                     {'delta': -.1}, {'g': -.2}, {'n': np.nan}])
def test_parameter_validity(parameters, changes):
    from dataclasses import asdict
    with pytest.raises(ValueError):
        Parameters(**{**asdict(parameters), **changes}).validate()

def test_steady_state_equilibrium(parameters):
    ss = steady_state(parameters)
    assert drift(ss['k_star'], parameters) == pytest.approx(0, abs=1e-12)
    assert ss['c_star'] == pytest.approx((1 - parameters.s) * ss['y_star'])

def test_simulation_matches_analytic_solution(parameters):
    # v=k^(1−α) solves a linear ODE: v*=s/b and rate=(1−α)b.
    ss = steady_state(parameters)
    initial = .5 * ss['k_star']
    path = simulate(parameters, initial)
    b = parameters.n + parameters.g + parameters.delta
    vstar = parameters.s / b
    analytic = (vstar + (initial ** (1 - parameters.alpha) - vstar) *
                np.exp(-(1 - parameters.alpha) * b * path.time)) ** (1 / (1 - parameters.alpha))
    np.testing.assert_allclose(path.capital_effective, analytic, rtol=1e-8)

def test_simulation_converges(parameters):
    ss = steady_state(parameters)
    path = simulate(parameters, ss['k_star'] / 2, years=400)
    assert path.capital_effective.iloc[-1] == pytest.approx(ss['k_star'], rel=1e-8)
    assert path.capital_effective.is_monotonic_increasing

def test_steady_state_is_fixed_point(parameters):
    k = steady_state(parameters)['k_star']
    np.testing.assert_allclose(simulate(parameters, k).capital_effective, k, rtol=1e-9)

def test_ols_against_closed_form():
    sample = pd.DataFrame({'year': range(2001, 2011), 'income_growth': [.01,.02,.03,.04,.05,.06,.07,.08,.09,.10],
                           'poverty_growth': [-.03,-.01,-.06,-.03,-.07,-.05,-.08,-.10,-.08,-.12]})
    model = fit(sample)
    x = np.c_[np.ones(len(sample)), sample.income_growth]
    beta = np.linalg.solve(x.T @ x, x.T @ sample.poverty_growth)
    np.testing.assert_allclose(model.params, beta, atol=1e-12)
    assert abs(np.dot(model.resid, sample.income_growth)) < 1e-12

def test_regression_gap_and_start_handling():
    years = list(range(2000, 2015))
    f = pd.DataFrame({'year': years, 'gdp_pc': np.exp(np.arange(15) * .03),
                       'poverty_national': np.exp(3 - np.arange(15) * .04)})
    f.loc[f.year.eq(2005), 'poverty_national'] = np.nan
    sample = regression_sample(f, 2001, 2014)
    assert 2001 not in sample.year.tolist()  # Cannot use 2000 below configured level start.
    assert 2005 not in sample.year.tolist() and 2006 not in sample.year.tolist()
    assert sample.poverty_growth.iloc[0] == pytest.approx(-.04)

def test_offline_fetch_missing_fails(tmp_path):
    with pytest.raises(FileNotFoundError, match='Offline cache missing'):
        fetch('https://example.invalid/never-request', tmp_path / 'absent', configuration(), offline=True)

def test_cache_tampering_detected(tmp_path):
    p = tmp_path / 'input.json'; p.write_text('changed')
    p.with_name(p.name + '.provenance.json').write_text(json.dumps({'sha256': 'wrong'}))
    with pytest.raises(ValueError, match='checksum mismatch'):
        fetch('https://example.invalid/never-request', p, configuration(), offline=True)

@pytest.fixture(scope='module')
def real_data():
    return preprocess(configuration())[0]

def test_official_pwt_checksum():
    assert verify_pwt(configuration())['publisher_checksum_match']

def test_real_schema_and_no_duplicates(real_data):
    validate_schema(real_data, ['year', 'rgdpna', 'gdp_pc', 'poverty_national'])
    assert real_data.countrycode.eq('IDN').all()

def test_real_growth_accounting_reconciliation(real_data):
    p, _ = calibrate(real_data, [2000, 2019])
    growth = account(real_data, p.alpha)
    np.testing.assert_allclose(growth.capital + growth.labour + growth.tfp, growth.gdp_growth, atol=1e-12)

def test_real_scenarios_common_initial_conditions(real_data):
    c = configuration(); p, _ = calibrate(real_data, c['calibration']['baseline'])
    paths, scenarios = scenario_analysis(p, c)
    assert scenarios.initial_k.nunique() == 1
    assert paths.groupby('scenario').first().capital_effective.nunique() == 1
    assert scenarios.loc[scenarios.scenario.str.startswith('Investment'), 'long_run_output_per_worker_growth'].eq(p.g).all()

def test_real_march_sample_consecutive(real_data):
    sample = regression_sample(real_data, 2006, 2026)
    assert sample.year.min() == 2007
    assert sample.year.diff().dropna().eq(1).all()
    audit = pd.read_csv(ROOT / 'data/metadata/poverty_reference_audit.csv')
    assert audit.loc[audit.year.between(2006, 2025), 'matches_march_with_rounding'].all()

def test_real_directional_pvalue_and_covariances(real_data):
    sample = regression_sample(real_data, 2006, 2026)
    ordinary = fit(sample); hc3 = fit(sample, 'HC3'); hac = fit(sample, 'HAC', 2)
    np.testing.assert_allclose(ordinary.params, hc3.params)
    np.testing.assert_allclose(ordinary.params, hac.params)
    table = coefficient_table(ordinary, 'OLS', sample)
    slope = table.loc[table.term.eq('income_growth')].iloc[0]
    expected = slope.p_two_sided / 2 if slope.coefficient < 0 else 1 - slope.p_two_sided / 2
    assert slope.p_one_sided_negative == pytest.approx(expected)

def test_generated_artifacts():
    for file in ['DATA_AVAILABILITY.md', 'METHODOLOGY.md', 'EMPIRICAL_FINDINGS.md', 'PRESENTATION_SUMMARY.md']:
        assert (ROOT / 'outputs/reports' / file).stat().st_size > 1000
    for stem in ['parameter_calibration', 'historical_growth_decomposition', 'regression_coefficients', 'regression_diagnostics']:
        for suffix in ['csv', 'xlsx', 'tex']:
            assert (ROOT / 'outputs/tables' / f'{stem}.{suffix}').stat().st_size > 20
    for category, stem in [('solow', 'steady_state'), ('poverty', 'growth_poverty_regression'), ('descriptive', 'real_gdp')]:
        for suffix in ['png', 'svg', 'pdf']:
            assert (ROOT / 'outputs/figures' / category / f'{stem}.{suffix}').stat().st_size > 1000

def test_notebook_outputs_have_no_errors():
    import nbformat
    notebooks = sorted((ROOT / 'notebooks').glob('*.ipynb'))
    assert len(notebooks) == 6
    for path in notebooks:
        book = nbformat.read(path, as_version=4)
        cells = [c for c in book.cells if c.cell_type == 'code']
        assert cells and all(c.execution_count is not None for c in cells)
        assert not any(o.output_type == 'error' for c in cells for o in c.outputs)
