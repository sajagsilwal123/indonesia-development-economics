"""Observed summary statistics, deliberately separate from model quantities."""
def descriptive_statistics(frame, start=1970):
    selected = frame.loc[frame.year.ge(start)]
    columns = ['rgdpna', 'gdp_pc', 'capital_per_worker', 'investment_pct', 'savings_pct',
               'poverty_national', 'poverty_international', 'hc']
    return selected[columns].describe().T.reset_index(names='variable')
