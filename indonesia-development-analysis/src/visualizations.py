"""Research graphics in PNG (300 dpi), SVG, PDF, plus selected slide variants."""
import os
os.environ.setdefault('MPLCONFIGDIR', str(__import__('pathlib').Path(__file__).resolve().parents[1] / '.mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd
import statsmodels.api as sm
from .solow_model import steady_state

COLORS = ['#176B87', '#D9843B', '#559E83', '#AA5C77', '#7159A6', '#566675']

def style():
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 15,
                         'axes.labelsize': 11, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.prop_cycle': plt.cycler(color=COLORS), 'figure.facecolor': 'white',
                         'axes.facecolor': 'white', 'savefig.facecolor': 'white',
                         'axes.grid': True, 'grid.alpha': .16, 'grid.linewidth': .6,
                         'svg.fonttype': 'none'})

def finish(fig, config, category, name, source, sample, presentation=False):
    fig.text(.07, .018, f'Source: {source}  |  Sample: {sample}', fontsize=8, color='#52606D', va='bottom')
    fig.tight_layout(rect=(0, .07, 1, 1))
    folder = config['paths']['outputs'] / 'figures' / category
    for ext in ['png', 'svg', 'pdf']:
        fig.savefig(folder / f'{name}.{ext}', dpi=300, bbox_inches='tight')
    if presentation:
        for axis in fig.axes:
            axis.title.set_fontsize(19)
            axis.tick_params(labelsize=12)
            axis.xaxis.label.set_fontsize(13)
            axis.yaxis.label.set_fontsize(13)
        fig.set_size_inches(11.7, 6.6)
        for ext in ['png', 'svg', 'pdf']:
            fig.savefig(folder / f'{name}_presentation.{ext}', dpi=300, bbox_inches='tight')
    plt.close(fig)

def crisis(axis):
    axis.axvspan(1997, 1999, alpha=.09, color=COLORS[3], label='Asian financial crisis')
    axis.axvspan(2020, 2021, alpha=.09, color=COLORS[5], label='COVID-19')

def series_plot(frame, columns, labels, title, ylabel, config, name, source, category='descriptive', factor=1, presentation=False):
    valid = frame.dropna(subset=columns, how='all')
    fig, ax = plt.subplots(figsize=(9, 5))
    for column, label in zip(columns, labels):
        ax.plot(valid.year, valid[column] * factor, label=label, lw=2)
    crisis(ax)
    ax.set(title=title, xlabel='Year', ylabel=ylabel)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(frameon=False, fontsize=8)
    finish(fig, config, category, name, source, f'{valid.year.min()}–{valid.year.max()}', presentation)

def descriptive_figures(frame, config):
    d = frame.loc[frame.year.ge(config['historical_start'])].copy()
    d['gdp_trillions'] = d.rgdpna / 1e6
    series_plot(d, ['gdp_trillions'], ['Real GDP'], 'Indonesia’s expanding economy', 'Trillions of 2021 US$ (PWT national prices)', config, 'real_gdp', 'PWT 11.0', presentation=True)
    series_plot(d, ['gdp_pc'], ['GDP per capita'], 'Real income per person', 'Constant 2015 US$ per person', config, 'real_gdp_per_capita', 'World Bank WDI', presentation=True)
    series_plot(d, ['dlog_rgdpna'], ['Real GDP log growth'], 'Growth, crises and recovery', 'Annual log growth (%)', config, 'annual_gdp_growth', 'PWT 11.0; author calculations', factor=100)
    series_plot(d, ['capital_per_worker'], ['Capital per employed person'], 'Capital deepening', '2021 US$ per employed person', config, 'capital_per_worker', 'PWT 11.0')
    series_plot(d, ['investment_pct', 'savings_pct'], ['Gross capital formation', 'Gross savings'], 'Investment and national savings', '% of GDP', config, 'investment_and_savings', 'World Bank WDI')

def solow_figures(growth, periods, params, paths, scenarios, config):
    source = 'PWT 11.0; author calculations (constant capital share)'
    columns = ['capital', 'labour', 'tfp']
    labels = ['Capital', 'Labour', 'TFP residual']
    fig, ax = plt.subplots(figsize=(11, 5))
    positive, negative = np.zeros(len(growth)), np.zeros(len(growth))
    for col, label in zip(columns, labels):
        values = growth[col].fillna(0).to_numpy() * 100
        ax.bar(growth.year, values, bottom=np.where(values >= 0, positive, negative), label=label, width=.85)
        positive += np.maximum(values, 0); negative += np.minimum(values, 0)
    ax.plot(growth.year, growth.gdp_growth * 100, color='#263238', lw=1, label='GDP log growth')
    ax.axhline(0, color='#52606D', lw=.7); ax.set(title='Annual sources of growth', xlabel='Growth observation end-year', ylabel='Log percentage points per year')
    ax.legend(frameon=False, ncol=4, fontsize=8)
    finish(fig, config, 'solow', 'annual_growth_contributions', source, f'{growth.year.min()}–{growth.year.max()}')
    fig, ax = plt.subplots(figsize=(11, 5))
    p = periods.iloc[:-1]
    pos, neg = np.zeros(len(p)), np.zeros(len(p))
    for col, label in zip(columns, labels):
        v = p[col].to_numpy()
        ax.bar(np.arange(len(p)), v, bottom=np.where(v >= 0, pos, neg), label=label, width=.6)
        pos += np.maximum(v, 0); neg += np.minimum(v, 0)
    ax.scatter(np.arange(len(p)), p.gdp_growth, color='#263238', marker='D', s=25, label='Total GDP')
    ax.axhline(0, color='#52606D', lw=.7)
    ax.set_xticks(np.arange(len(p)), [x.split(':')[0] for x in p.period])
    ax.set(title='Capital accumulation dominates the growth decomposition', xlabel='Historical period (end-year assignment)', ylabel='Average annual log percentage points')
    ax.legend(frameon=False, ncol=4, fontsize=8)
    finish(fig, config, 'solow', 'period_growth_decomposition', source, f'{growth.year.min()}–{growth.year.max()}', True)
    series_plot(growth, ['tfp', 'dlog_rtfpna'], ['Calculated TFP residual', 'Published PWT TFP'],
                'Two measures of productivity growth', 'Annual log growth (%)', config, 'tfp_comparison',
                'PWT 11.0; residual uses stock and employment, PWT adjusts input quality', 'solow', factor=100)
    ss = steady_state(params)
    grid = np.linspace(0, 1.8 * ss['k_star'], 400)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(grid, params.s * grid ** params.alpha, label=r'Investment $s k^\alpha$', lw=2)
    ax.plot(grid, ss['break_even_rate'] * grid, label=r'Break-even $(n+g+\delta)k$', lw=2)
    ax.axvline(ss['k_star'], color=COLORS[5], ls='--', label=f"k* = {ss['k_star']:.2f}")
    ax.set(title='Calibrated Solow steady state', xlabel='Capital per effective worker (model units)', ylabel='Investment and break-even investment (model units)')
    ax.legend(frameon=False)
    finish(fig, config, 'solow', 'steady_state', 'Calibrated Solow model; normalized production coefficient', 'Calibration 2000–2019', True)
    mapping = [('capital_effective', 'Capital per effective worker', 'Model units', 'capital_convergence'),
               ('output_effective', 'Output per effective worker', 'Model units', 'output_trajectories'),
               ('consumption_effective', 'Consumption per effective worker', 'Model units', 'consumption_trajectories'),
               ('output_actual_worker', 'Output per actual worker', 'Index (common initial output = 100)', 'worker_output'),
               ('capital_relative_to_own_ss', 'Convergence toward each scenario’s steady state', 'k / scenario k*', 'relative_convergence')]
    for col, title, ylabel, name in mapping:
        fig, ax = plt.subplots(figsize=(9, 5))
        for label, path in paths.groupby('scenario', sort=False):
            values = path[col]
            if col == 'output_actual_worker': values = values / values.iloc[0] * 100
            ax.plot(path.time, values, label=label, lw=2)
        ax.set(title=title, xlabel='Years after hypothetical scenario begins', ylabel=ylabel)
        ax.legend(frameon=False, fontsize=8, ncol=2)
        finish(fig, config, 'solow', name, 'Conditional Solow scenarios; A(0)=1; common initial k; not forecasts', '50-year simulation', name == 'worker_output')
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    axes[0].barh(scenarios.scenario, scenarios.k_star, color=COLORS)
    axes[0].set(title='Steady-state effective capital', xlabel='Model units')
    axes[1].barh(scenarios.scenario, scenarios.long_run_output_per_worker_growth * 100, color=COLORS)
    axes[1].set(title='Long-run worker output growth', xlabel='% per year (continuous rate)')
    finish(fig, config, 'solow', 'scenario_comparison', 'Conditional Solow model; higher investment changes levels, g changes growth', 'Six scenarios', True)

def poverty_figures(frame, results, config):
    d = frame.loc[frame.year.ge(config['poverty_start'])]
    sample, model = results['sample'], results['baseline']
    period = f'{sample.year.min()}–{sample.year.max()} growth observations; N={len(sample)}'
    source = 'World Bank WDI (national poverty from official surveys); author OLS'
    series_plot(d, ['poverty_national'], ['National poverty rate'], 'Poverty has declined, with setbacks', '% of population', config, 'national_poverty', 'World Bank WDI / BPS', 'poverty', presentation=True)
    series_plot(d, ['gdp_pc'], ['Real GDP per capita'], 'Growth and household living standards', 'Constant 2015 US$ per person', config, 'gdp_per_capita', 'World Bank WDI', 'poverty')
    paired = d.dropna(subset=['gdp_pc', 'poverty_national']).copy()
    paired['income_index'] = 100 * paired.gdp_pc / paired.gdp_pc.iloc[0]
    paired['poverty_index'] = 100 * paired.poverty_national / paired.poverty_national.iloc[0]
    series_plot(paired, ['income_index', 'poverty_index'], ['Real GDP per capita', 'National poverty'],
                'Rising income, falling poverty', f'Index ({paired.year.iloc[0]} = 100)', config,
                'indexed_income_poverty', 'World Bank WDI; author calculations', 'poverty', presentation=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.scatter(sample.income_growth * 100, sample.poverty_growth * 100, s=35, alpha=.8)
    for _, row in sample.iterrows():
        if row['influential_4_over_n'] or row.year in [2020, 2021]:
            ax.annotate(str(int(row.year)), (100 * row.income_growth, 100 * row.poverty_growth), xytext=(5, 4), textcoords='offset points', fontsize=8)
    grid = pd.DataFrame({'income_growth': np.linspace(sample.income_growth.min(), sample.income_growth.max(), 150)})
    prediction = model.get_prediction(sm.add_constant(grid, has_constant='add')).summary_frame()
    ax.plot(grid.income_growth * 100, prediction['mean'] * 100, color=COLORS[1], label='OLS fitted mean')
    ax.fill_between(grid.income_growth * 100, prediction.mean_ci_lower * 100, prediction.mean_ci_upper * 100, alpha=.17, color=COLORS[1], label='95% confidence interval for mean')
    ax.axhline(0, color='#52606D', lw=.6)
    ax.set(title='The estimated growth–poverty association', xlabel='Real GDP per capita annual log growth (%)', ylabel='National poverty annual log change (%)')
    ax.legend(frameon=False, fontsize=8)
    finish(fig, config, 'poverty', 'growth_poverty_regression', source, period, True)
    series_plot(sample, ['poverty_growth', 'fitted'], ['Observed poverty growth', 'Fitted OLS'],
                'Observed and fitted poverty changes', 'Annual log change (%)', config, 'actual_fitted', source, 'poverty', factor=100)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].scatter(sample.fitted * 100, sample.residual * 100)
    axes[0].axhline(0, lw=1, color=COLORS[5]); axes[0].set(xlabel='Fitted annual poverty change (%)', ylabel='Residual (log pp)', title='Residuals vs fitted')
    axes[1].plot(sample.year, sample.residual * 100, marker='o'); axes[1].axhline(0, lw=1, color=COLORS[5])
    axes[1].set(xlabel='Growth observation end-year', ylabel='Residual (log pp)', title='Residuals over time')
    finish(fig, config, 'poverty', 'residual_analysis', source, period)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].hist(sample.residual * 100, bins='auto', color=COLORS[0], alpha=.8, edgecolor='white')
    axes[0].set(xlabel='Residual (log pp)', ylabel='Count', title='Residual distribution')
    sm.qqplot(sample.residual, line='s', ax=axes[1], markerfacecolor=COLORS[0], markeredgecolor=COLORS[0])
    axes[1].set_title('Normal Q–Q plot')
    finish(fig, config, 'poverty', 'residual_distribution', source, period)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.stem(sample.year, sample.cooks_distance, basefmt=' ')
    ax.axhline(4 / len(sample), color=COLORS[1], ls='--', label='Screening threshold 4/N')
    for _, row in sample.loc[sample.influential_4_over_n].iterrows():
        ax.annotate(str(int(row.year)), (row.year, row.cooks_distance), xytext=(5, 3), textcoords='offset points')
    ax.set(title='Influential observations are retained', xlabel='Growth observation end-year', ylabel="Cook’s distance")
    ax.legend(frameon=False)
    finish(fig, config, 'poverty', 'cooks_distance', source, period)
    coefficients = results['coefficients'].query("term == 'income_growth'")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.errorbar(coefficients.coefficient, np.arange(len(coefficients)),
                xerr=np.vstack([coefficients.coefficient - coefficients.ci_lower, coefficients.ci_upper - coefficients.coefficient]),
                fmt='o', color=COLORS[0], capsize=4)
    ax.set_yticks(np.arange(len(coefficients)), [f'{r.specification} (N={r.n})' for r in coefficients.itertuples()])
    ax.axvline(0, color=COLORS[5], ls='--'); ax.invert_yaxis()
    ax.set(title='Coefficient stability and uncertainty', xlabel='Poverty elasticity estimate and 95% confidence interval')
    finish(fig, config, 'poverty', 'robustness_coefficients', source + '; international line is a different poverty concept', period, True)
