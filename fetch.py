#!/usr/bin/env python3
"""
Fetch annual Gold & Silver statistics from USGS Data Series 140 ("Historical
Statistics for Mineral and Material Commodities in the United States") into
data/gold.csv and data/silver.csv.

Sources (scraped live to get the current file URLs):
    https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140
    https://www.usgs.gov/media/files/silver-historical-statistics-data-series-140
License: works of the U.S. Federal Government - public domain. This repo is
dedicated to the public domain worldwide via CC0 1.0 - see LICENSE.

"Unit value" = value of U.S. apparent consumption per metric ton - an annual
average-price proxy, NOT a quoted market fix.
Column usd_per_troy_oz = nominal_unit_value_usd_per_t / 32150.746575.

Usage:
    python3 fetch.py [--push]
"""
import datetime as dt
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

M_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
PAGES = {
    'gold': 'https://www.usgs.gov/media/files/gold-historical-statistics-data-series-140',
    'silver': 'https://www.usgs.gov/media/files/silver-historical-statistics-data-series-140',
}
TROY_OZ_PER_TONNE = 32150.746575
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')
YEAR_RE = re.compile(r'^(19|20)\d{2}$')
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def http_get(url: str) -> bytes:
    req = Request(url, headers={'User-Agent': UA})
    with urlopen(req, timeout=120) as resp:
        return resp.read()


def find_xlsx_url(page_url: str) -> str:
    html = http_get(page_url).decode('utf-8', errors='replace')
    urls = re.findall(r'https://[^"\']+ds140-[a-z]+-\d{4}\.xlsx', html)
    if not urls:
        raise SystemExit(f'ERROR: no ds140 *.xlsx link found on {page_url}')
    return urls[0]


def parse_xlsx(raw: bytes) -> list:
    zf = zipfile.ZipFile(io.BytesIO(raw))
    sheet = next(n for n in zf.namelist() if n.startswith('xl/worksheets/'))
    shared = []
    if 'xl/sharedStrings.xml' in zf.namelist():
        ssroot = ET.fromstring(zf.read('xl/sharedStrings.xml'))
        shared = [''.join(t.text or '' for t in si.iter(M_NS + 't'))
                  for si in ssroot.findall(M_NS + 'si')]
    rows = []
    for row in ET.fromstring(zf.read(sheet)).iter(M_NS + 'row'):
        cells = {}
        for c in row.iter(M_NS + 'c'):
            val = c.find(M_NS + 'v')
            text = val.text if val is not None else ''
            if c.get('t') == 's':
                text = shared[int(text)] if text else ''
            col = re.match(r'([A-Z]+)', c.get('r')).group(1)
            cells[col] = (text or '').strip()
        rows.append(cells)
    return rows


def float_value(raw: str):
    try:
        return float(raw)
    except ValueError:
        return None


def extract(rows) -> list:
    header = next(c for c in rows if c.get('A') == 'Year')
    col_uv = next(col for col, v in header.items()
                  if v.startswith('Unit value ($'))
    col_uv98 = next(col for col, v in header.items() if '98$/t' in v)
    out = []
    for cells in rows:
        year = cells.get('A', '')
        nominal, real98 = cells.get(col_uv, ''), cells.get(col_uv98, '')
        nominal_f = float_value(nominal)
        if nominal_f is None:
            continue  # "NA"
        real98_f = float_value(real98)
        usd_oz = nominal_f / TROY_OZ_PER_TONNE
        out.append((year,
                    f'{nominal_f:g}',
                    f'{real98_f:g}' if real98_f is not None else 'NA',
                    f'{usd_oz:.4f}'))
    return out


def write_csv(path: Path, series) -> None:
    with path.open('w', newline='') as fh:
        fh.write('year,unit_value_nominal_usd_per_t,unit_value_1998_usd_per_t,'
                 'usd_per_troy_oz\n')
        for row in series:
            fh.write(','.join(row) + '\n')


def commit_and_maybe_push(msg: str) -> None:
    subprocess.run(['git', 'add', 'data'], cwd=ROOT, check=False)
    status = subprocess.run(['git', 'status', '--porcelain', 'data'], cwd=ROOT,
                            capture_output=True, text=True)
    dirty = bool(status.stdout.strip())
    if dirty:
        subprocess.run(['git', 'commit', '-m', msg], cwd=ROOT, check=False)
        print(f'git: committed "{msg}"')
    else:
        print('git: no data changes')
    if dirty and '--push' in sys.argv:
        subprocess.run(['git', 'push'], cwd=ROOT, check=False)


def main() -> None:
    for metal, page in PAGES.items():
        url = find_xlsx_url(page)
        print(f'{metal}: {url}')
        series = extract(parse_xlsx(http_get(url)))
        write_csv(DATA / f'{metal}.csv', series)
        print(f'{metal}.csv: {len(series)} rows, first {series[0]}, last {series[-1]}')
    commit_and_maybe_push(f'data: update {dt.datetime.now(dt.timezone.utc):%Y-%m-%d}')


if __name__ == '__main__':
    main()
