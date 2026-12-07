"""Create or execute the six thin, explanatory research notebooks."""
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
        ('01_data_collection', 'Data collection and source verification',
         r'''We use PWT 11.0 and a single WDI vintage. PWT supplies output, capital,
employment, factor shares, productivity, depreciation, human capital and population.
WDI supplies national savings, investment, real GDP per capita and national/international
poverty. Definitions come from the publisher's workbook Legend and WDI indicator metadata.
PWT dollars are 2021-based; WDI income is in constant 2015 US dollars. Levels are never
spliced. Offline collection verifies immutable cached inputs without contacting a server.
The PWT mirror is accepted only because it matches the publisher's official SHA-1.
Missing documents and precise manual acquisition instructions remain explicit.''',
         ["from src.data_collection import collect, verify_pwt\nmanifest = collect(config, offline=True)\ndisplay(pd.DataFrame(manifest)[['file', 'url', 'sha256']])\ndisplay(verify_pwt(config))",
          "display(pd.read_csv(ROOT / 'data/metadata/pwt_data_dictionary.csv'))\ndisplay(pd.read_csv(ROOT / 'data/metadata/wdi_data_dictionary.csv')[['variable','indicator','definition']])\ndisplay(Markdown((ROOT / 'outputs/reports/DATA_AVAILABILITY.md').read_text()))"]),
        ('02_data_preprocessing', 'Calendar-aware preprocessing and survey consistency',
         r'''For a series $x_t$, growth is $\Delta\ln x_t=\ln(x_t/x_{t-1})$.
Both levels must be positive, observed and exactly one calendar year apart. Missing levels
remain missing; a multi-year gap is never treated as annual growth. Country-year keys must
be unique, units are standardized and investment/savings percentages become fractions.
National poverty levels for baseline OLS start in 2006 to retain March survey timing.
Earlier observations remain available descriptively. WDI's one-decimal values are checked
against independent BPS March releases within their rounding tolerance. Survey redesigns
and full-year GDP versus March poverty remain limitations.''',
         ["from src.preprocessing import preprocess, log_growth\nframe, coverage = preprocess(config)\ndisplay(coverage)\ndisplay(frame.tail(12))",
          "display(pd.read_csv(ROOT / 'data/metadata/poverty_reference_audit.csv'))\nassert not frame.year.duplicated().any()\nassert frame.countrycode.eq('IDN').all()\nprint('No duplicates; missing poverty was not interpolated.')"]),
        ('03_descriptive_analysis', 'Historical development and descriptive evidence',
         r'''Descriptive evidence establishes the observed scale and timing of Indonesia's
growth and poverty reduction without imposing a causal interpretation. PWT GDP is total
real output, while WDI GDP per capita divides output by the population. Capital per worker
uses employment rather than total population. National savings and domestic investment
are distinct in an open economy. Percentage-point poverty changes differ from relative
percentage changes. Crisis shading identifies 1997–1999 and 2020–2021, and does not itself
estimate an effect.''',
         ["from src.preprocessing import preprocess\nfrom src.descriptive_analysis import descriptive_statistics\nframe, _ = preprocess(config)\ndisplay(descriptive_statistics(frame, config['historical_start']))",
          "for name in ['real_gdp', 'real_gdp_per_capita', 'capital_per_worker', 'investment_and_savings']:\n    display(Image(filename=str(ROOT / 'outputs/figures/descriptive' / (name+'.png'))))\ndisplay(Image(filename=str(ROOT / 'outputs/figures/poverty/indexed_income_poverty.png')))"] ),
        ('04_solow_growth_model', 'Solow model, growth accounting and conditional scenarios',
         r'''The standard production function is $Y=K^\alpha(AL)^{1-\alpha}$.
Writing $Z=A^{1-\alpha}$ yields
$\Delta\ln Y=\alpha\Delta\ln K+(1-\alpha)\Delta\ln L+\Delta\ln Z$.
The residual is defined by subtraction and is not a pure innovation measure.
$g_A=g_Z/(1-\alpha)$. Baseline $\alpha$ is the 2000–2019 average capital share;
all other parameters use the same complete calibration years. The published PWT
TFP series adjusts inputs differently, so equality is not expected.

For $k=K/(AL)$, $y=k^\alpha$ and $\dot k=sk^\alpha-(n+g+\delta)k$.
If $0<s<1$, $0<\alpha<1$ and $n+g+\delta>0$,
$k^*=[s/(n+g+\delta)]^{1/(1-\alpha)}$, $y^*=(k^*)^\alpha$ and
$c^*=(1-s)y^*$. Initial capital is half the baseline steady state, with $A(0)=1$.
Normalized units are theoretical, not observed dollars. Solve_ivp simulates six
conditional scenarios over 50 years. $Y/L=e^{gt}k^\alpha$ grows at $g$ in the long run.
Higher investment changes levels and transitional growth; it does not permanently
increase the standard model's long-run worker-output growth rate.''',
         ["from src.preprocessing import preprocess\nfrom src.solow_model import calibrate, steady_state, scenario_analysis, drift\nfrom src.growth_accounting import account, period_table\nframe, _ = preprocess(config)\nparams, details = calibrate(frame, config['calibration']['baseline'])\ngrowth = account(frame, params.alpha, config['historical_start'], config['solow_end'])\ndisplay(params, details, period_table(growth))\nss = steady_state(params)\ndisplay(ss)\nassert abs(drift(ss['k_star'], params)) < 1e-12\npaths, scenarios = scenario_analysis(params, config)\ndisplay(scenarios)",
          "display(pd.read_csv(ROOT / 'outputs/tables/parameter_calibration.csv'))\nfor name in ['period_growth_decomposition', 'tfp_comparison', 'steady_state', 'scenario_comparison', 'worker_output']:\n    display(Image(filename=str(ROOT / 'outputs/figures/solow' / (name+'.png'))))"]),
        ('05_growth_poverty_regression', 'Growth–poverty OLS, diagnostics and robustness',
         r'''Estimate $\Delta\ln P_t=\beta_0+\beta_1\Delta\ln y_t+\varepsilon_t$
with positive consecutive national poverty and real GDP-per-capita levels. Here $y$
is income per capita, not effective-worker output. A 1% income rise is associated
with approximately $\beta_1$% relative poverty change, not $\beta_1$ percentage points.
Conventional OLS tests $H_0:\beta_1=0$ against $H_1:\beta_1<0$ using the lower-tail
Student t probability. Two-sided p-values and 95% intervals are also reported.

HC3 and HAC change covariance estimates but not coefficients. HAC lag length is
$\lfloor4(N/100)^{2/9}\rfloor$ (at least one), with finite-sample correction and t inference.
Pre-2020 and excluding-2020/2021 samples are prespecified; differences are calculated
before exclusions. An international $3.00/day (2021 PPP) series is an exploratory check
within the same vintage, with incomplete WDI survey-round metadata.

ADF, Breusch–Pagan, Durbin–Watson, Breusch–Godfrey and residual influence diagnostics
have limited small-sample power. Jarque–Bera is skipped below 20 observations.
Cook's D flags are not deletion rules. High leverage can make HC3 much less precise
than conventional inference; significance must be assessed across the actual checks.
Omitted distribution, employment, prices and welfare programmes, endogeneity and March
survey/full-year GDP timing prevent causal interpretations.''',
         ["from src.preprocessing import preprocess\nfrom src.poverty_regression import analyse\nframe, _ = preprocess(config)\nresults = analyse(frame, config)\nprint(results['baseline'].summary())\ndisplay(results['coefficients'])\ndisplay(results['diagnostics'])\ndisplay(results['sample'][['year','poverty_growth','income_growth','cooks_distance','leverage']])",
          "for name in ['growth_poverty_regression', 'robustness_coefficients', 'residual_analysis', 'residual_distribution', 'cooks_distance']:\n    display(Image(filename=str(ROOT / 'outputs/figures/poverty' / (name+'.png'))))"]),
        ('06_results_summary', 'Verified findings and presentation narrative',
         r'''The generated findings below distinguish observed history, accounting identities,
conditional theoretical scenarios and statistical associations. The seven-slide narrative
is designed for approximately 8–10 minutes. Conventional statistical significance is
insufficient when robust covariance and subsample results reveal sensitivity. Policy
discussion remains conditional because neither model identifies the effects of specific
interventions. The bibliography is generated from verified Crossref DOI records.''',
         ["display(Markdown((ROOT / 'outputs/reports/EMPIRICAL_FINDINGS.md').read_text()))",
          "display(Markdown((ROOT / 'outputs/reports/PRESENTATION_SUMMARY.md').read_text()))\ndisplay(Markdown((ROOT / 'references/BIBLIOGRAPHY.md').read_text()))"]),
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
