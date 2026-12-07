"""Run the complete analysis from official cached/downloaded historical data."""
import argparse
import logging
import os
from dataclasses import asdict
from pathlib import Path
import sys
import pandas as pd
from src.common import configuration, export_table, json_write
from src.data_collection import collect
from src.preprocessing import preprocess
from src.descriptive_analysis import descriptive_statistics
from src.growth_accounting import account, period_table
from src.solow_model import calibrate, steady_state, scenario_analysis
from src.poverty_regression import analyse
from src.reporting import write_reports

def run(config=None, offline=False, figures=True):
    c = config or configuration()
    logs = c['paths']['outputs'] / 'reports' / 'pipeline.log'
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[logging.StreamHandler(), logging.FileHandler(logs)], force=True)
    logging.info('Collecting and verifying official datasets')
    collect(c, offline)
    frame, coverage = preprocess(c)
    export_table(descriptive_statistics(frame, c['historical_start']), 'descriptive_statistics', c)
    params, calibration_meta = calibrate(frame, c['calibration']['baseline'])
    rows, steady_rows = [], []
    for label, period, alpha in [('Baseline', c['calibration']['baseline'], None)] + [
        (f'{p[0]}–{p[1]}', p, None) for p in c['calibration']['alternatives']] + [
        ('α=1/3', c['calibration']['baseline'], 1/3)]:
        p, details = calibrate(frame, period, alpha)
        rows.append({'specification': label, **asdict(p), **details})
        steady_rows.append({'specification': label, **steady_state(p)})
    calibration, steady = pd.DataFrame(rows), pd.DataFrame(steady_rows)
    export_table(calibration, 'parameter_calibration', c)
    export_table(steady, 'steady_states', c)
    growth = account(frame, params.alpha, c['historical_start'], c['solow_end'])
    periods = period_table(growth)
    export_table(periods, 'historical_growth_decomposition', c)
    export_table(growth[['year', 'gdp_growth', 'capital', 'labour', 'tfp', 'technology', 'dlog_rtfpna']], 'annual_growth_accounting', c)
    sensitivity_growth = account(frame, 1/3, c['historical_start'], c['solow_end'])
    export_table(period_table(sensitivity_growth), 'growth_accounting_alpha_one_third', c)
    paths, scenarios = scenario_analysis(params, c)
    paths.to_csv(c['paths']['outputs'] / 'simulations' / 'solow_trajectories.csv', index=False)
    export_table(scenarios, 'scenario_comparison', c)
    logging.info('Estimating national poverty OLS and prespecified robustness checks')
    regression = analyse(frame, c)
    sample = regression['sample']
    sample.to_csv(c['paths']['processed'] / 'regression_sample.csv', index=False)
    export_table(regression['coefficients'], 'regression_coefficients', c)
    export_table(regression['diagnostics'], 'regression_diagnostics', c)
    export_table(sample[['year', 'poverty_growth', 'income_growth', 'fitted', 'residual', 'cooks_distance', 'leverage', 'influential_4_over_n']], 'regression_influence', c)
    regression['baseline'].summary().as_text()
    (c['paths']['outputs'] / 'regression' / 'baseline_ols.txt').write_text(regression['baseline'].summary().as_text())
    academic = []
    for name, group in regression['coefficients'].groupby('specification', sort=False):
        slope = group.loc[group.term.eq('income_growth')].iloc[0]
        constant = group.loc[group.term.eq('const')].iloc[0]
        academic.append({'Specification': name, 'Elasticity': f'{slope.coefficient:.3f} ({slope.std_error:.3f})',
                         '95% CI': f'[{slope.ci_lower:.3f}, {slope.ci_upper:.3f}]', 'Two-sided p': slope.p_two_sided,
                         'One-sided p (negative)': slope.p_one_sided_negative,
                         'Intercept': f'{constant.coefficient:.4f} ({constant.std_error:.4f})',
                         'N': slope.n, 'R-squared': slope.r_squared, 'Adjusted R-squared': slope.adjusted_r_squared,
                         'F statistic': slope.f_statistic, 'F p-value': slope.f_pvalue,
                         'Growth years': f'{slope.first_growth_year}–{slope.last_growth_year}'})
    export_table(pd.DataFrame(academic), 'regression_academic', c)
    if figures:
        logging.info('Exporting research and presentation figures (PNG/SVG/PDF)')
        from src.visualizations import style, descriptive_figures, solow_figures, poverty_figures
        style()
        descriptive_figures(frame, c)
        solow_figures(growth, periods, params, paths, scenarios, c)
        poverty_figures(frame, regression, c)
    write_reports(frame, coverage, periods, calibration, steady, scenarios, growth, regression, c)
    logging.info('Complete. Reports: %s', c['paths']['outputs'] / 'reports')
    return {'frame': frame, 'growth': growth, 'regression': regression, 'params': params, 'scenarios': scenarios}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true', help='Use verified local cache only; no network calls')
    parser.add_argument('--config', type=Path)
    parser.add_argument('--skip-figures', action='store_true', help='Recompute tables/reports without rendering charts')
    args = parser.parse_args()
    try:
        run(configuration(args.config), args.offline, not args.skip_figures)
    except Exception:
        logging.exception('Pipeline failed. No synthetic substitute was used. See README for acquisition instructions.')
        sys.exit(1)

if __name__ == '__main__':
    main()
