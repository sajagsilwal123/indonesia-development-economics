"""Strict schemas, calendar-aware differences and unfilled annual observations."""
import json
import numpy as np
import pandas as pd
from .data_collection import INDICATORS
from .common import export_table, json_write

PWT_VARIABLES = ['rgdpna', 'rnna', 'emp', 'labsh', 'rtfpna', 'delta', 'hc', 'pop']

def validate_schema(frame, required, keys=('year',)):
    missing = set(required) - set(frame.columns)
    if missing:
        raise ValueError(f'Missing required columns: {sorted(missing)}')
    if frame.duplicated(list(keys)).any():
        raise ValueError(f'Duplicate observations for {keys}')
    if not pd.api.types.is_integer_dtype(frame['year']):
        raise ValueError('Years must be integers')

def log_growth(frame, column):
    """Δln x at year t uses t−1 only, never bridges gaps or missing levels."""
    if not frame['year'].is_monotonic_increasing or frame['year'].duplicated().any():
        raise ValueError('Growth requires unique ascending years')
    values = frame[column]
    valid = values.gt(0) & values.shift().gt(0) & frame.year.diff().eq(1)
    return np.log(values.where(values.gt(0))).diff().where(valid)

def preprocess(config):
    raw, meta = config['paths']['raw'], config['paths']['metadata']
    pwt_all = pd.read_excel(raw / 'pwt110.xlsx', sheet_name='Data')
    pwt = pwt_all.loc[pwt_all.countrycode.eq(config['country']), ['countrycode', 'year'] + PWT_VARIABLES].copy()
    pwt['year'] = pwt.year.astype(int)
    validate_schema(pwt, ['countrycode', 'year'] + PWT_VARIABLES)
    if not pwt.countrycode.eq('IDN').all():
        raise ValueError('Country mismatch')
    for variable in ['rgdpna', 'rnna', 'emp', 'rtfpna', 'hc', 'pop']:
        if pwt[variable].dropna().le(0).any():
            raise ValueError(f'Nonpositive {variable}')
    for variable in ['labsh', 'delta']:
        if not pwt[variable].dropna().between(0, 1, inclusive='neither').all():
            raise ValueError(f'Invalid fractional {variable}')
    annual = pd.DataFrame({'year': range(int(pwt.year.min()), config['poverty_end'] + 1)})
    footnotes, versions, dictionary = [], [], []
    for code, column in INDICATORS.items():
        payload = json.loads((raw / f'wdi_{code}.json').read_text())
        if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
            raise ValueError(f'Invalid WDI payload for {code}')
        header, observations = payload
        if int(header.get('pages', 1)) != 1:
            raise ValueError('WDI pagination incomplete')
        if any(item.get('countryiso3code') != 'IDN' for item in observations):
            raise ValueError('WDI country mismatch')
        w = pd.DataFrame({'year': [int(x['date']) for x in observations],
                          column: [x['value'] for x in observations]}).sort_values('year')
        validate_schema(w, ['year', column])
        annual = annual.merge(w, on='year', how='left', validate='one_to_one')
        for item in observations:
            if item['value'] is not None:
                footnotes.append({'indicator': code, 'year': int(item['date']), 'value': item['value'],
                                  'footnote': item.get('footnote', ''),
                                  'obs_status': item.get('obs_status', '')})
        definition = json.loads((meta / f'wdi_definition_{code}.json').read_text())[1][0]
        if definition['id'] != code or definition['source']['id'] != '2':
            raise ValueError('Unexpected WDI definition/source')
        dictionary.append({'variable': column, 'indicator': code, 'source': 'WDI',
                           'definition': definition['name'], 'notes': definition['sourceNote'],
                           'organization': definition['sourceOrganization']})
        versions.append({'indicator': code, **header})
    frame = annual.merge(pwt, on='year', how='left', validate='one_to_one').sort_values('year').reset_index(drop=True)
    frame['countrycode'] = 'IDN'
    for col in PWT_VARIABLES + list(INDICATORS.values()):
        frame[col] = pd.to_numeric(frame[col], errors='raise')
    for col in ['gdp_pc', 'poverty_national', 'poverty_international']:
        if frame[col].dropna().le(0).any():
            raise ValueError(f'Cannot log nonpositive {col}')
    for col in ['poverty_national', 'poverty_international']:
        if not frame[col].dropna().between(0, 100).all():
            raise ValueError(f'Invalid poverty rate {col}')
    frame['investment'] = frame.investment_pct / 100
    frame['savings'] = frame.savings_pct / 100
    frame['capital_per_worker'] = frame.rnna / frame.emp
    frame['pwt_gdp_pc'] = frame.rgdpna / frame['pop']
    for col in ['rgdpna', 'rnna', 'emp', 'rtfpna', 'hc', 'gdp_pc', 'poverty_national', 'poverty_international']:
        frame['dlog_' + col] = log_growth(frame, col)
    frame.to_csv(config['paths']['processed'] / 'indonesia_annual.csv', index=False)
    pwt.to_csv(config['paths']['processed'] / 'pwt_indonesia_original_units.csv', index=False)
    coverage = []
    for col in PWT_VARIABLES + list(INDICATORS.values()):
        study = frame.loc[frame.year.ge(config['historical_start']), ['year', col]]
        observed = study.loc[study[col].notna(), 'year']
        coverage.append({'variable': col, 'first': int(observed.min()) if len(observed) else None,
                         'last': int(observed.max()) if len(observed) else None, 'observations': len(observed),
                         'missing_years': ','.join(study.loc[study[col].isna(), 'year'].astype(str))})
    coverage = pd.DataFrame(coverage)
    export_table(coverage, 'data_coverage', config)
    frame.loc[frame.year.ge(config['historical_start']), ['year'] + PWT_VARIABLES + list(INDICATORS.values())].isna().assign(
        year=frame.loc[frame.year.ge(config['historical_start']), 'year']).to_csv(meta / 'missing_data_by_year.csv', index=False)
    pd.DataFrame(footnotes).to_csv(meta / 'wdi_observation_footnotes.csv', index=False)
    json_write(meta / 'wdi_vintages.json', versions)
    pd.DataFrame(dictionary).to_csv(meta / 'wdi_data_dictionary.csv', index=False)
    legend = pd.read_excel(raw / 'pwt110.xlsx', sheet_name='Legend')
    legend.loc[legend.iloc[:, 0].isin(PWT_VARIABLES)].to_csv(meta / 'pwt_data_dictionary.csv', index=False)
    # Independent official BPS reference values identify the March series. WDI
    # is rounded to one decimal; a tolerance handles that published rounding.
    bps_march = dict(zip(range(2006, 2026), [17.75, 16.58, 15.42, 14.15, 13.33, 12.49,
        11.96, 11.37, 11.25, 11.22, 10.86, 10.64, 9.82, 9.41, 9.78, 10.14, 9.54, 9.36, 9.03, 8.47]))
    audit = frame.loc[frame.year.between(config['poverty_start'], config['poverty_end']), ['year', 'poverty_national']].copy()
    audit['bps_march_reference_pct'] = audit.year.map(bps_march)
    audit['matches_march_with_rounding'] = (audit.poverty_national - audit.bps_march_reference_pct).abs().le(.051)
    audit['baseline_eligible_level'] = audit.year.ge(config['national_poverty_consistent_start']) & audit.matches_march_with_rounding
    audit['notes'] = np.where(audit.year.lt(2006), 'Excluded: earlier survey reference periods',
                              np.where(audit.poverty_national.isna(), 'No WDI national estimate', 'BPS March; WDI rounded to 0.1 pp'))
    audit.to_csv(meta / 'poverty_reference_audit.csv', index=False)
    unexpected = audit.loc[audit.year.ge(config['national_poverty_consistent_start']) & audit.poverty_national.notna() & ~audit.matches_march_with_rounding]
    if len(unexpected):
        raise ValueError(f'Poverty round requires renewed manual verification: {unexpected.year.tolist()}')
    return frame, coverage
