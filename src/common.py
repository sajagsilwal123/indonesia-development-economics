"""Shared configuration, provenance and academic table exports."""
from pathlib import Path
import hashlib
import json
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]

def configuration(path=None):
    config = yaml.safe_load(Path(path or ROOT / 'config.yaml').read_text())
    for key, value in config['paths'].items():
        config['paths'][key] = ROOT / value
        config['paths'][key].mkdir(parents=True, exist_ok=True)
    for folder in ['tables', 'regression', 'simulations', 'reports',
                   'figures/solow', 'figures/poverty', 'figures/descriptive']:
        (config['paths']['outputs'] / folder).mkdir(parents=True, exist_ok=True)
    return config

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def json_write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, default=str, allow_nan=False) + '\n')

def export_table(frame, name, config):
    path = config['paths']['outputs'] / 'tables' / name
    frame.to_csv(path.with_suffix('.csv'), index=False)
    frame.to_excel(path.with_suffix('.xlsx'), index=False)
    path.with_suffix('.tex').write_text(frame.to_latex(index=False, float_format='%.4f', escape=True))
