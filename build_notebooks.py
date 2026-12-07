"""Build or run six notebooks for a quick first look at the data."""
import argparse
import os
from pathlib import Path
import sys
import nbformat as nbf

ROOT = Path(__file__).resolve().parent
SETUP = '''from pathlib import Path
import sys
ROOT = Path.cwd() if (Path.cwd() / 'config.yaml').exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT))
import pandas as pd
from IPython.display import display, Markdown, Image
from src.common import configuration
config = configuration()
'''

def build():
    definitions = [
        ('01_data_collection', 'Get the data',
         '''Check the saved data from Penn World Table and the World Bank.
PWT covers output, capital and workers; the World Bank adds income per person,
investment, savings and poverty. The tables below show what each variable means.
This notebook uses the included files, so it works offline.''',
         ["from src.data_collection import collect, verify_pwt\nmanifest = collect(config, offline=True)\ndisplay(pd.DataFrame(manifest)[['file', 'url', 'sha256']])\ndisplay(verify_pwt(config))",
          "display(pd.read_csv(ROOT / 'data/metadata/pwt_data_dictionary.csv'))\ndisplay(pd.read_csv(ROOT / 'data/metadata/wdi_data_dictionary.csv')[['variable','indicator','definition']])"]),
        ('02_data_preprocessing', 'Clean and check the data',
         '''Keep Indonesia's yearly data and check for missing values and duplicates.
Calculate growth only when the previous year's value is available; leave missing
poverty values blank. The poverty regression uses March surveys from 2006 onward
to keep survey timing consistent.''',
         ["from src.preprocessing import preprocess, log_growth\nframe, coverage = preprocess(config)\ndisplay(coverage)\ndisplay(frame.tail(12))",
          "display(pd.read_csv(ROOT / 'data/metadata/poverty_reference_audit.csv'))\nassert not frame.year.duplicated().any()\nassert frame.countrycode.eq('IDN').all()\nprint('No duplicates; missing poverty was not interpolated.')"]),
        ('03_descriptive_analysis', 'Look at the trends',
         '''Plot output, income per person, capital per worker, investment and poverty.
Look for changes around the Asian financial crisis and COVID-19, shown by shaded
areas. These charts give a first look at how Indonesia has changed over time.''',
         ["from src.preprocessing import preprocess\nfrom src.descriptive_analysis import descriptive_statistics\nframe, _ = preprocess(config)\ndisplay(descriptive_statistics(frame, config['historical_start']))",
          "for name in ['real_gdp', 'real_gdp_per_capita', 'capital_per_worker', 'investment_and_savings']:\n    display(Image(filename=str(ROOT / 'outputs/figures/descriptive' / (name+'.png'))))\ndisplay(Image(filename=str(ROOT / 'outputs/figures/poverty/indexed_income_poverty.png')))"] ),
        ('04_solow_growth_model', 'What drives growth?',
         '''Split GDP growth into capital, workers and a productivity residual.
The residual is what those two inputs do not explain; it is not just technology.

Use 2000–2019 averages to set up the Solow model, then try six 50-year scenarios.
Compare investment, productivity growth and depreciation changes. These are
what-if examples in model units, not forecasts. Higher investment raises the
long-run output level; productivity growth sets the long-run growth rate per worker.''',
         ["from src.preprocessing import preprocess\nfrom src.solow_model import calibrate, steady_state, scenario_analysis, drift\nfrom src.growth_accounting import account, period_table\nframe, _ = preprocess(config)\nparams, details = calibrate(frame, config['calibration']['baseline'])\ngrowth = account(frame, params.alpha, config['historical_start'], config['solow_end'])\ndisplay(params, details, period_table(growth))\nss = steady_state(params)\ndisplay(ss)\nassert abs(drift(ss['k_star'], params)) < 1e-12\npaths, scenarios = scenario_analysis(params, config)\ndisplay(scenarios)",
          "display(pd.read_csv(ROOT / 'outputs/tables/parameter_calibration.csv'))\nfor name in ['period_growth_decomposition', 'tfp_comparison', 'steady_state', 'scenario_comparison', 'worker_output']:\n    display(Image(filename=str(ROOT / 'outputs/figures/solow' / (name+'.png'))))"]),
        ('05_growth_poverty_regression', 'Does growth go with lower poverty?',
         '''Compare yearly changes in income per person and poverty using a simple OLS line.
A negative coefficient means higher income growth tends to go with falling poverty.
It describes a relative percentage change, not a percentage-point change.

Check whether the result holds with different samples and uncertainty estimates.
Pay attention to unusual years such as 2020. This is a small sample and shows
an association, not proof that growth caused the poverty change.''',
         ["from src.preprocessing import preprocess\nfrom src.poverty_regression import analyse\nframe, _ = preprocess(config)\nresults = analyse(frame, config)\nprint(results['baseline'].summary())\ndisplay(results['coefficients'])\ndisplay(results['diagnostics'])\ndisplay(results['sample'][['year','poverty_growth','income_growth','cooks_distance','leverage']])",
          "for name in ['growth_poverty_regression', 'robustness_coefficients', 'residual_analysis', 'residual_distribution', 'cooks_distance']:\n    display(Image(filename=str(ROOT / 'outputs/figures/poverty' / (name+'.png'))))"]),
        ('06_results_summary', 'Quick takeaways',
         '''Bring together the main growth results and the growth–poverty link.
Treat these as early findings: focus on the size of the changes and whether the
poverty result is stable across checks. The detailed reports remain in `outputs/reports/`.''',
         ["import json\nsummary = json.loads((ROOT / 'outputs/reports/empirical_results.json').read_text())\ndisplay(Markdown(f\"\"\"### Growth at a glance (1970–2023)\n- Average annual GDP growth: **{summary['gdp_log_growth_pct']:.2f}%**, using log changes.\n- Contributions: capital **{summary['capital_contribution_log_pp']:.2f}**, workers **{summary['labour_contribution_log_pp']:.2f}**, productivity residual **{summary['tfp_contribution_log_pp']:.2f}** log percentage points.\n\n### Growth and poverty\n- Estimated poverty elasticity: **{summary['baseline_poverty_elasticity']:.2f}**, based on **{summary['regression_n']}** yearly changes.\n- Roughly, 1% higher income per person goes with a **{abs(summary['baseline_poverty_elasticity']):.2f}% {'fall' if summary['baseline_poverty_elasticity'] < 0 else 'rise'}** in the poverty rate, relative to its starting level.\n\"\"\"))",
          "comparison = pd.read_csv(ROOT / 'outputs/tables/regression_academic.csv')\ndisplay(comparison[['Specification', 'Elasticity', '95% CI', 'N']])\ndisplay(Markdown('The ranges show uncertainty around each estimate. If a range crosses zero, the direction is less clear. Here, HC3 and both national subsample ranges cross zero, so the poverty link should be treated as tentative. These comparisons do not establish cause and effect.'))"]),
    ]
    (ROOT / 'notebooks').mkdir(exist_ok=True)
    for name, title, explanation, cells in definitions:
        book = nbf.v4.new_notebook()
        book.metadata.kernelspec = {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}
        book.metadata.language_info = {'name': 'python', 'version': '.'.join(map(str, sys.version_info[:3]))}
        book.cells = [nbf.v4.new_markdown_cell('# ' + title + '\n\n' + explanation), nbf.v4.new_code_cell(SETUP)]
        book.cells += [nbf.v4.new_code_cell(code) for code in cells]
        nbf.write(book, ROOT / 'notebooks' / (name + '.ipynb'))

def execute():
    from nbclient import NotebookClient
    from jupyter_client.kernelspec import KernelSpecManager
    import json
    # A project-local kernel specification binds execution to the running interpreter.
    kernel_root = ROOT / '.jupyter_runtime' / 'kernels'
    kernel_dir = kernel_root / 'indonesia-analysis'
    kernel_dir.mkdir(parents=True, exist_ok=True)
    (kernel_dir / 'kernel.json').write_text(json.dumps({'argv': [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
        'display_name': 'Indonesia analysis', 'language': 'python'}))
    os.environ['JUPYTER_PATH'] = str(kernel_root.parent)
    os.environ['JUPYTER_RUNTIME_DIR'] = str(ROOT / '.jupyter_runtime')
    os.environ['IPYTHONDIR'] = str(ROOT / '.ipython')
    for path in sorted((ROOT / 'notebooks').glob('*.ipynb')):
        book = nbf.read(path, as_version=4)
        client = NotebookClient(book, timeout=300, kernel_name='indonesia-analysis',
                                resources={'metadata': {'path': str(ROOT)}})
        client.execute()
        nbf.write(book, path)
        print('Executed:', path.name, flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--execute-only', action='store_true')
    args = parser.parse_args()
    if not args.execute_only: build()
    if args.execute or args.execute_only: execute()
