"""Continuous-time standard Solow calibration and conditional simulations."""
from dataclasses import dataclass, asdict, replace
import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from .growth_accounting import account

@dataclass(frozen=True)
class Parameters:
    alpha: float
    s: float
    n: float
    g: float
    delta: float

    def validate(self):
        if not all(np.isfinite(list(asdict(self).values()))):
            raise ValueError('All parameters must be finite')
        if not (0 < self.alpha < 1 and 0 < self.s < 1 and 0 <= self.delta < 1):
            raise ValueError('Invalid alpha, investment or depreciation')
        if self.n + self.g + self.delta <= 0:
            raise ValueError('Positive break-even rate required')
        return self

def calibrate(frame, period, alpha=None):
    selected = frame.loc[frame.year.between(*period)].dropna(
        subset=['labsh', 'investment', 'delta', 'dlog_emp', 'dlog_rgdpna', 'dlog_rnna'])
    if len(selected) < 5:
        raise ValueError('At least five complete annual observations needed for calibration')
    share = float((1 - selected.labsh).mean()) if alpha is None else float(alpha)
    ga = account(frame, share, *period).set_index('year').loc[selected.year]
    params = Parameters(share, float(selected.investment.mean()), float(selected.dlog_emp.mean()),
                        float(ga.technology.mean()), float(selected.delta.mean())).validate()
    return params, {'first_year': int(selected.year.min()), 'last_year': int(selected.year.max()),
                    'observations': len(selected), 'savings': float(selected.savings.mean())}

def steady_state(params):
    p = params.validate()
    rate = p.n + p.g + p.delta
    k = (p.s / rate) ** (1 / (1 - p.alpha))
    return {'k_star': k, 'y_star': k ** p.alpha, 'c_star': (1 - p.s) * k ** p.alpha,
            'break_even_rate': rate, 'convergence_rate': (1 - p.alpha) * rate,
            'half_life_years': np.log(2) / ((1 - p.alpha) * rate),
            'long_run_output_per_worker_growth': p.g}

def drift(k, p):
    return p.s * k ** p.alpha - (p.n + p.g + p.delta) * k

def simulate(params, initial, years=50, points=501):
    p = params.validate()
    if initial <= 0 or years <= 0 or points < 2:
        raise ValueError('Invalid simulation settings')
    time = np.linspace(0, years, points)
    result = solve_ivp(lambda t, k: drift(k, p), (0, years), [initial], t_eval=time,
                       rtol=1e-10, atol=1e-12)
    if not result.success or np.any(result.y <= 0):
        raise RuntimeError(result.message)
    capital = result.y[0]
    output = capital ** p.alpha
    return pd.DataFrame({'time': time, 'capital_effective': capital, 'output_effective': output,
                         'consumption_effective': (1 - p.s) * output,
                         'output_actual_worker': np.exp(p.g * time) * output,
                         'capital_relative_to_own_ss': capital / steady_state(p)['k_star']})

def scenario_analysis(params, config):
    scenarios = {'Baseline': params, 'Investment +5 pp': replace(params, s=params.s + .05),
                 'Investment −5 pp': replace(params, s=params.s - .05),
                 'Technology +1 pp': replace(params, g=params.g + .01),
                 'Technology −1 pp': replace(params, g=params.g - .01),
                 'Depreciation +1 pp': replace(params, delta=params.delta + .01)}
    settings = config['simulation']
    initial = settings['initial_fraction_of_baseline_steady_state'] * steady_state(params)['k_star']
    trajectories, summary = [], []
    for label, p in scenarios.items():
        path = simulate(p, initial, settings['years'], settings['points'])
        path['scenario'] = label
        trajectories.append(path)
        summary.append({'scenario': label, **asdict(p), **steady_state(p),
                        'initial_k': initial, 'terminal_k': path.capital_effective.iloc[-1],
                        'terminal_worker_output_index': 100 * path.output_actual_worker.iloc[-1] / path.output_actual_worker.iloc[0]})
    return pd.concat(trajectories, ignore_index=True), pd.DataFrame(summary)
