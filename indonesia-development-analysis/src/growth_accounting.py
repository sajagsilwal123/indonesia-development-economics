"""Exact constant-share logarithmic growth accounting with endpoint dating."""
import numpy as np
import pandas as pd

PERIODS = [(1970, 1982, 'Oil-led development'), (1983, 1996, 'Industrialization / exports'),
           (1997, 1999, 'Asian financial crisis'), (2000, 2019, 'Recovery / sustained growth'),
           (2020, 2023, 'Pandemic / recovery')]

def account(frame, alpha, start=1970, end=2023):
    if not 0 < alpha < 1:
        raise ValueError('alpha must be between 0 and 1')
    df = frame.loc[frame.year.between(start, end)].copy()
    df['gdp_growth'] = df.dlog_rgdpna
    df['capital'] = alpha * df.dlog_rnna
    df['labour'] = (1 - alpha) * df.dlog_emp
    df['tfp'] = df.gdp_growth - df.capital - df.labour
    df['technology'] = df.tfp / (1 - alpha)
    complete = df[['gdp_growth', 'capital', 'labour', 'tfp']].dropna()
    error = (complete[['capital', 'labour', 'tfp']].sum(axis=1) - complete.gdp_growth).abs().max()
    if not np.isfinite(error) or error > 1e-12:
        raise ArithmeticError('Growth accounting does not reconcile')
    return df

def period_table(growth):
    rows = []
    periods = PERIODS + [(int(growth.year.min()), int(growth.year.max()), 'Full sample')]
    columns = ['gdp_growth', 'capital', 'labour', 'tfp']
    for start, end, label in periods:
        selected = growth.loc[growth.year.between(start, end)].dropna(subset=columns)
        rows.append({'period': f'{start}–{min(end, int(growth.year.max()))}: {label}',
                     'observations': len(selected), **(100 * selected[columns].mean()).to_dict()})
    return pd.DataFrame(rows)
