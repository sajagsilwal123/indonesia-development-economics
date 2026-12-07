"""Download official vintages; retain bytes, metadata, URLs and SHA-256 checksums.

No fallback to fabricated observations. Offline mode never makes network requests.
"""
import logging
import hashlib
import json
from datetime import datetime, timezone
from urllib.parse import quote
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd
from .common import digest, json_write

LOG = logging.getLogger(__name__)
PWT_URL = 'https://dataverse.nl/api/access/datafile/554105'
GUIDE_URL = 'https://dataverse.nl/api/access/datafile/554025'
INDICATORS = {
    'NY.GNS.ICTR.ZS': 'savings_pct',
    'NE.GDI.TOTL.ZS': 'investment_pct',
    'NY.GDP.PCAP.KD': 'gdp_pc',
    'SI.POV.NAHC': 'poverty_national',
    'SI.POV.DDAY': 'poverty_international',
}
DOIS = ['10.2307/1884513', '10.2307/1926047', '10.2307/2118477',
        '10.1023/A:1020139631000', '10.1016/S0305-750X(01)00072-9',
        '10.1016/j.jdeveco.2008.08.003', '10.1257/aer.20130954']
DOCUMENTS = {
    'pwt110_user_guide.pdf': GUIDE_URL,
    'pwt110_whats_new.pdf': 'https://dataverse.nl/api/access/datafile/554031',
    'pwt_landing.html': 'https://www.rug.nl/ggdc/productivity/pwt/',
    'bps_poverty_methodology.html': 'https://www.bps.go.id/en/news/2025/05/02/702/memahami-perbedaan-',
    'wb_poverty_lines.html': 'https://www.worldbank.org/en/news/factsheet/2025/06/13/updated-global-poverty-lines-indonesia',
}
PWT_CATALOG = 'https://dataverse.nl/api/datasets/:persistentId/?persistentId=doi:10.34894/FABVLR'
PWT_MIRROR = 'https://raw.githubusercontent.com/digobaptistagarcia/penn-world-economy-analysis/main/pwt110.xlsx'

def verify_pwt(config):
    catalog = json.loads((config['paths']['metadata'] / 'pwt_dataverse_catalog.json').read_text())['data']['latestVersion']
    official = next(x['dataFile'] for x in catalog['files'] if x['dataFile']['filename'] == 'pwt110.xlsx')
    if official['checksum']['type'] != 'SHA-1':
        raise ValueError('Unexpected publisher checksum algorithm')
    actual = hashlib.sha1((config['paths']['raw'] / 'pwt110.xlsx').read_bytes()).hexdigest()
    if actual != official['checksum']['value']:
        raise ValueError('PWT workbook does not match publisher checksum; do not analyse this file.')
    result = {'release': 'PWT 11.0', 'dataverse_version': f"{catalog['versionNumber']}.{catalog['versionMinorNumber']}",
              'datafile_id': official['id'], 'sha1': actual, 'publisher_checksum_match': True}
    json_write(config['paths']['metadata'] / 'pwt_verification.json', result)
    return result

def session(config):
    s = requests.Session()
    s.headers['User-Agent'] = 'PHBS-Indonesia-research/1.0 (academic reproducibility)'
    retry = Retry(total=config['network']['retries'], backoff_factor=1,
                  status_forcelist=[429, 500, 502, 503, 504])
    s.mount('https://', HTTPAdapter(max_retries=retry))
    return s

def fetch(url, path, config, offline=False):
    """Immutable cache: verify saved checksum, or download atomically."""
    meta_path = path.with_name(path.name + '.provenance.json')
    if path.exists():
        if meta_path.exists():
            import json
            meta = json.loads(meta_path.read_text())
            if digest(path) != meta['sha256']:
                raise ValueError(f'Cache checksum mismatch: {path}; restore original or refresh explicitly.')
        else:
            # Allows a user-supplied official download; never claim its original download date.
            json_write(meta_path, {'url': url, 'registered_utc': datetime.now(timezone.utc).isoformat(),
                                  'retrieved_utc': None, 'sha256': digest(path),
                                  'note': 'Existing official file registered; original download time unknown.'})
        LOG.info('Cache: %s', path.name)
        return path
    if offline:
        raise FileNotFoundError(f'Offline cache missing: {path}. Download {url} to this exact path.')
    LOG.info('Downloading %s', url)
    response = session(config).get(url, timeout=config['network']['timeout'])
    response.raise_for_status()
    if not response.content:
        raise ValueError(f'Empty response: {url}')
    temporary = path.with_name(path.name + '.part')
    temporary.write_bytes(response.content)
    temporary.replace(path)
    json_write(meta_path, {'url': url, 'resolved_url': response.url,
                          'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                          'sha256': digest(path), 'bytes': len(response.content),
                          'last_modified': response.headers.get('Last-Modified')})
    return path

def collect(config, offline=False):
    raw, metadata = config['paths']['raw'], config['paths']['metadata']
    fetch(PWT_CATALOG, metadata / 'pwt_dataverse_catalog.json', config, offline)
    try:
        fetch(PWT_URL, raw / 'pwt110.xlsx', config, offline)
    except requests.RequestException as error:
        LOG.warning('Official PWT storage failed: %s; attempting checksum-verifiable mirror.', error)
        fetch(PWT_MIRROR, raw / 'pwt110.xlsx', config, offline)
    verify_pwt(config)
    for indicator in INDICATORS:
        fetch(f'https://api.worldbank.org/v2/country/IDN/indicator/{indicator}?format=json&per_page=20000&footnote=y',
              raw / f'wdi_{indicator}.json', config, offline)
        fetch(f'https://api.worldbank.org/v2/indicator/{indicator}?format=json',
              metadata / f'wdi_definition_{indicator}.json', config, offline)
    # Optional network-hosted documentation; the publisher's embedded Legend is required.
    status_path = metadata / 'acquisition_status.json'
    status = json.loads(status_path.read_text()) if status_path.exists() else {}
    for name, url in DOCUMENTS.items():
        if name in status and not (metadata / name).exists():
            LOG.warning('Documentation previously unavailable: %s; see manual instructions.', name)
            continue
        try:
            optional_config = {**config, 'network': {'timeout': 20, 'retries': 0}}
            fetch(url, metadata / name, optional_config, offline)
            status[name] = 'Available in cache'
        except (requests.RequestException, FileNotFoundError) as error:
            status[name] = str(error)
            LOG.warning('Optional documentation unavailable: %s: %s', name, error)
    json_write(status_path, status)
    for doi in DOIS:
        fetch('https://api.crossref.org/works/' + quote(doi, safe=''),
              metadata / ('doi_' + doi.replace('/', '_').replace(':', '_') + '.json'), config, offline)
    legend = pd.read_excel(raw / 'pwt110.xlsx', sheet_name='Legend')
    legend.to_csv(metadata / 'pwt110_original_legend.csv', index=False)
    manifests = []
    for directory in (raw, metadata):
        for item in sorted(directory.glob('*.provenance.json')):
            record = json.loads(item.read_text())
            record['file'] = str(item.relative_to(raw.parent.parent)).removesuffix('.provenance.json')
            manifests.append(record)
    json_write(metadata / 'download_manifest.json', manifests)
    return manifests
