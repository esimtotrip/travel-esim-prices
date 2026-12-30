# SPDX-License-Identifier: MIT
# Copyright (c) 2026 eSIMtoTrip
"""Verify a retail snapshot, fetch a consistent version, and prepare a Zenodo deposit."""
import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://esimtotrip.com/data'
CC = 'https://creativecommons.org/licenses/by/4.0/'
REPO = 'https://github.com/esimtotrip/travel-esim-prices'
TITLE = 'Travel eSIM retail prices by destination from eSIMtoTrip'
# Snapshot version -> (Zenodo publication date, record ID for this version).
PUBLISHED = {
    '2026.12.30-083102': ('2026-12-30', '25793458'),
}
FILES = ['data/esim-prices.' + ext for ext in ('json', 'csv', 'xlsx')]
FIELDS = ('destination scope data_type data_mb data_gb days billing_unit price_rub total_rub '
          'price_per_gb_rub min_days max_days daily_high_speed_gb reduced_mbps coverage_codes '
          'operators name plan_id url checked_at').split()
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
RID = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def download():
    files, ids = {}, set()
    for key in FILES:
        url = 'https://esimtotrip.com/feeds/' + Path(key).name
        with urllib.request.urlopen(url, timeout=90) as r:
            require(r.headers.get('X-Data-Stale') == 'false', 'Missing or stale feed')
            ids.add(r.headers.get('X-Snapshot-Id'))
            files[key] = r.read()
    require(ids == {json.loads(files[FILES[0]])['snapshot_id']},
            'Version changed during download. Retry the complete export.')
    return files


def check_excel(content, plans):
    with ZipFile(io.BytesIO(content)) as z:
        require(z.testzip() is None, 'Invalid XLSX archive')
        rels = ET.fromstring(z.read('xl/worksheets/_rels/sheet1.xml.rels'))
        urls = {r.get('Id'): r.get('Target') for r in rels}
        sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    rows = sheet.find(NS + 'sheetData')
    require(len(rows) == len(plans) + 1, 'Incorrect Excel row count')
    require(sheet.find(NS + 'autoFilter').get('ref') == f'A1:T{len(rows)}', 'Excel filter')
    require(len(sheet.findall('.//' + NS + 'pane')) == 1, 'Excel panes')
    links = {a.get('ref'): urls[a.get(RID)] for a in sheet.find(NS + 'hyperlinks')}
    for i, row in enumerate(rows, 1):
        values = [None] * len(FIELDS)
        for cell in row:
            col = ord(cell.get('r')[0]) - 65
            require(cell.find(NS + 'f') is None, 'Unexpected Excel formula')
            if cell.get('t') == 'inlineStr':
                values[col] = cell.findtext(NS + 'is/' + NS + 't')
            else:
                values[col] = Decimal(cell.findtext(NS + 'v'))
        if i == 1:
            require(values == FIELDS, 'Excel column mismatch')
        else:
            plan = plans[i - 2]
            require(values == [plan[k] for k in FIELDS], f'Excel mismatch at row {i}')
            if i <= 65531:
                require(links.get(f'S{i}') == plan['url'], f'Excel link at row {i}')


def csv_value(value):
    if value is None:
        return ''
    if isinstance(value, str) and re.match(r'^[\s\x00-\x1f]*[=+@-]', value):
        return "'" + value
    return str(value)


def check(files):
    data = json.loads(files[FILES[0]], parse_float=Decimal)
    plans = data['plans']
    require(data['source'] == SOURCE and data['license'] == CC and data['schema_version'] == '1.0.0', 'Unexpected source or schema')
    require(len(plans) == data['count'] > 0, 'JSON count mismatch')
    # The exporter writes the plans array last as compact UTF-8 JSON.
    payload = files[FILES[0]].rstrip().rpartition(b',"plans":')[2]
    require(payload.endswith(b']}') and hashlib.sha256(payload[:-1]).hexdigest() == data['snapshot_id'],
            'The snapshot ID does not match the JSON records')
    require(data['checked_at'].endswith('Z'), 'Expected UTC date')
    datetime.fromisoformat(data['checked_at'][:-1])
    for field in ('url', 'plan_id'):
        require(len({p[field] for p in plans}) == len(plans), 'Duplicate ' + field)
    reader = csv.reader(io.StringIO(files[FILES[1]].decode('utf-8-sig'), newline=''))
    require(next(reader) == FIELDS, 'CSV column mismatch')
    for i, p in enumerate(plans, 2):
        require(set(p) == set(FIELDS) and p['checked_at'] == data['checked_at'], f'Row schema or date {i}')
        require(p['url'].startswith('https://esimtotrip.com/products/') and p['plan_id'], f'Product {i}')
        require(next(reader, None) == [csv_value(p[k]) for k in FIELDS], f'CSV mismatch at row {i}')
        require(p['billing_unit'] in ('day','plan') and p['min_days'] <= p['days'] <= p['max_days'], f'Term {i}')
        total = Decimal(p['price_rub']) * (p['days'] if p['billing_unit']=='day' else 1)
        require(total.quantize(Decimal('.01'), rounding=ROUND_HALF_UP) == p['total_rub'] > 0, f'Total {i}')
        if p['data_type'] == 'fixed':
            require(p['data_gb'] * 1024 == p['data_mb'] > 0, f'Volume {i}')
            unit = (Decimal(p['total_rub']) / p['data_gb']).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
            require(unit == p['price_per_gb_rub'], f'Price per GB {i}')
        else:
            require(p['data_type']=='unlimited' and all(p[k] is None for k in ('data_mb','data_gb','price_per_gb_rub')), f'Unlimited plan {i}')
    require(next(reader, None) is None, 'Extra CSV rows')
    check_excel(files[FILES[2]], plans)
    print(f"Verified {len(plans)} rows in JSON, CSV and XLSX at {data['checked_at']}")
    return data


def checksums(files):
    return ''.join(f'{hashlib.sha256(b).hexdigest()}  {p}\n' for p,b in sorted(files.items())).encode()


def documents(data):
    stamp = data['checked_at']
    version = stamp[:10].replace('-', '.') + '-' + stamp[11:19].replace(':', '')
    plans = data['plans']
    fixed = sum(p['data_type']=='fixed' for p in plans)
    countries = len({p['coverage_codes'] for p in plans if p['scope']=='country'})
    regions = len({p['destination'] for p in plans if p['scope']!='country'})
    source = ('Первый срез собран из публичного каталога сайта с 08:29:45 по 08:31:02 UTC. Список карточек совпал с [картой товаров](https://esimtotrip.com/sitemap/products.xml). '
              'Время последнего пересчёта цен в этом источнике отсутствует.\n\n'
              'The initial export used the public catalogue. Product URLs matched the product sitemap. The last repricing time was unavailable.'
              if stamp=='2026-12-30T08:31:02.619Z'
              else 'Выгрузка сайта / Website export — https://esimtotrip.com/feeds/esim-prices.json')
    summary = f"""# Сведения о выпуске / Release summary

eSIMtoTrip · [Источник / Source]({SOURCE}) · [CC BY 4.0]({CC})

| Показатель / Metric | Значение / Value |
|---|---|
| Версия / Version | {version} |
| Дата выгрузки / Export time (UTC) | {stamp} |
| Пересчёт цен / Repricing (UTC) | {data['prices_updated_at'] or '—'} |
| Уникальные тарифы / Unique plans | {len(plans)} |
| Фиксированный объём / Fixed allowance | {fixed} |
| Безлимит / Unlimited | {len(plans)-fixed} |
| Страны с местными пакетами / Local markets | {countries} |
| Региональные и глобальные направления / Regional and global destinations | {regions} |

{source}

Snapshot ID — `{data['snapshot_id']}`

eSIMtoTrip. [{TITLE}]({SOURCE}). Version {version}. [CC BY 4.0]({CC}).
"""
    cff = f"""cff-version: 1.2.0
message: "Please cite the snapshot version, eSIMtoTrip and the original dataset URL."
type: dataset
title: "{TITLE}"
authors:
  - name: "eSIMtoTrip"
    website: "https://esimtotrip.com/"
version: "{version}"
license: CC-BY-4.0
url: "{SOURCE}"
repository-artifact: "{REPO}"
"""
    metadata = dict(title=TITLE, version=version, resource_type='Dataset', visibility='Public',
                    creators=[dict(type='Organization', name='eSIMtoTrip')], publisher='Zenodo',
                    license='Creative Commons Attribution 4.0 International (CC BY 4.0)',
                    languages=['Russian','English'], keywords=['eSIM','travel','mobile data','telecommunications','retail prices','Russia','RUB'],
                    description=f"""This snapshot contains {len(plans):,} unique travel eSIM products available from eSIMtoTrip at {stamp}. It covers {countries} destinations with local plans and {regions} regional or global destinations. There are {fixed:,} fixed-volume and {len(plans)-fixed:,} unlimited plans. Each product is listed once, with its coverage codes, regular unit price in RUB, billing unit, default duration and total, validity limits, network operators where specified, and a direct product URL. Prices exclude coupons and personal discounts. The observations describe a single seller and cannot be interpreted as market averages. No customer or order records are included. CSV, JSON and XLSX contain identical observations. See FIELDS.md for definitions. Credit eSIMtoTrip, link to {SOURCE} and indicate changes. For historical comparisons cite the exact release.""",
                    related_identifiers=[dict(relation='IsDocumentedBy',scheme='URL',identifier=SOURCE),
                                         dict(relation='IsDocumentedBy',scheme='URL',identifier=REPO+'/blob/v'+version+'/FIELDS.md')])
    return version, summary.encode(), cff.encode(), metadata


def github_citation(version, cff):
    # A DOI is assigned after deposit. Keep the original Zenodo ZIP reproducible.
    if version not in PUBLISHED:
        return cff
    date, record = PUBLISHED[version]
    return cff + (
        f'date-released: "{date}"\n'
        f'doi: "10.5281/zenodo.{record}"\n'
        f'repository: "https://zenodo.org/records/{record}"\n'
    ).encode()


def release(mode):
    files = download() if mode=='refresh' else {key:(ROOT/key).read_bytes() for key in FILES}
    data = check(files)
    version, summary, cff, meta = documents(data)
    docs={'SHA256SUMS':checksums(files),'SNAPSHOT.md':summary,
          'CITATION.cff':github_citation(version, cff)}
    if mode=='refresh':
        for key, body in {**files,**docs}.items():
            (ROOT/key).write_bytes(body)
    else:
        for key, body in docs.items():
            require((ROOT/key).read_bytes()==body, 'Release mismatch: '+key)
    if mode=='check':
        return
    out=ROOT/'dist'/version
    out.mkdir(exist_ok=True,parents=True)
    bundle={**files, 'README.md':summary, 'CITATION.cff':cff,
            'FIELDS.md':(ROOT/'FIELDS.md').read_bytes(),
            'CC-BY-4.0.txt':(ROOT/'LICENSES/CC-BY-4.0.txt').read_bytes()}
    bundle['SHA256SUMS']=checksums(bundle)
    stamp=datetime.fromisoformat(data['checked_at'][:-1]).timetuple()[:6]
    with ZipFile(out/f'esimtotrip-prices-{version}.zip','w') as z:
        for key,body in sorted(bundle.items()):
            z.writestr(ZipInfo(key,stamp),body,compress_type=ZIP_DEFLATED)
    (out/'zenodo-fields.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Release tag: v'+version)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['check','build','refresh'])
    release(parser.parse_args().mode)
