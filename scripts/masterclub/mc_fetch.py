#!/usr/bin/env python3
"""
Download the Masterclub price lists from masterclub.com.ua when they change and
convert them into TSV files for the PHP scripts.

Sources (public, no login):
  price500.xls   https://masterclub.com.ua/images/companies/1/Price/price500.xls   column "Ts 500" (TS500 below), USD
  price2000.xls  https://masterclub.com.ua/images/companies/1/Price/price2000.xls  column "Ts 2000" (TS2000 below), USD (our purchase price)
  mc500.xml      https://masterclub.com.ua/mc500.xml  YML: stock, vendor, category, pictures, price UAH (= Ts 500)

A file is downloaded only when its Last-Modified header differs from the one stored in
<base>/state.json (or with --force). Results:
  <base>/src/<file>                    last good copy of every source
  <base>/archive/<YYYYmmdd_HHMMSS>_<xls>  every new xls version
  <base>/current/prices.tsv            code, sheet, group, name, quality, p500, p2000, avail500, avail2000
  <base>/current/xml.tsv               code, stock, vendor, category path, price_uah, url, name, pictures (|)
  <base>/current/meta.json             generation times, USD rate, counts
  <base>/fetch.log                     one line per check

Run with: python3 -I scripts/masterclub/mc_fetch.py --base=save/masterclub [--force]
xlrd is loaded from <base>/pylib (pip install --target).
"""
import json
import os
import re
import sys
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime

SOURCES = {
    'price500.xls': 'https://masterclub.com.ua/images/companies/1/Price/price500.xls',
    'price2000.xls': 'https://masterclub.com.ua/images/companies/1/Price/price2000.xls',
    'mc500.xml': 'https://masterclub.com.ua/mc500.xml',
}
UA = 'Mozilla/5.0'  # the full Chrome UA string gets 403 on the xls files (checked 2026-12-19)
MIN_CODES = 10000          # a full price list has ~13400 codes
HEADER_ROW = 6             # 0-based row: code | product | quality | price | availability | order
# Sheet header labels, written as escapes to keep the source ASCII (Russian text of the price list)
H_CODE, H_NAME, H_QUALITY, H_AVAIL = '\u041a\u043e\u0434', '\u0422\u043e\u0432\u0430\u0440', '\u041a\u0430\u0447\u0435\u0441\u0442\u0432\u043e', '\u041d\u0430\u043b\u0438\u0447\u0438\u0435'
TS500, TS2000 = '\u0426 500', '\u0426 2000'


def log(base, msg):
    line = datetime.now().strftime('%Y-%m-%d %H:%M:%S') + ' ' + msg
    print(line)
    with open(os.path.join(base, 'fetch.log'), 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def curl(url, head=False, timeout=180):
    """Fetch with the curl binary: the site answers 403 to Python urllib, curl passes.
    Returns (headers dict with lower-case keys, body bytes)."""
    cmd = ['curl', '-sS', '--fail', '--compressed', '-L', '-m', str(timeout), '-A', UA, '-D', '-']
    cmd += ['-I'] if head else []
    p = subprocess.run(cmd + [url], capture_output=True)
    if p.returncode != 0:
        raise RuntimeError('curl exit %d: %s' % (p.returncode, p.stderr.decode('utf-8', 'replace').strip()))
    out = p.stdout
    headers, body = {}, out
    # skip every header block (redirects produce several), body follows the last blank line of headers
    while body.startswith(b'HTTP/'):
        sep = body.find(b'\r\n\r\n')
        block, body = (body, b'') if sep < 0 else (body[:sep], body[sep + 4:])
        headers = {}
        for line in block.split(b'\r\n')[1:]:
            k, _, v = line.decode('latin-1').partition(':')
            headers[k.strip().lower()] = v.strip()
    return headers, body


def write_atomic(path, data, mode='w'):
    tmp = path + '.tmp'
    if 'b' in mode:
        with open(tmp, mode) as f:
            f.write(data)
    else:
        with open(tmp, mode, encoding='utf-8', newline='') as f:
            f.write(data)
    os.replace(tmp, path)


def num(v):
    s = str(v).strip().replace('\xa0', '').replace(' ', '').replace(',', '.')
    if s == '':
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_xls(path, price_header):
    """Return ({code: row}, [generation stamps]) for one price list."""
    import xlrd
    book = xlrd.open_workbook(path, logfile=open(os.devnull, 'w'))
    out, stamps = {}, []
    for sh in book.sheets():
        head = [str(c.value).strip() for c in sh.row(HEADER_ROW)]
        if head[:5] != [H_CODE, H_NAME, H_QUALITY, price_header, H_AVAIL]:
            raise ValueError('%s / %s: unexpected header %r' % (os.path.basename(path), sh.name, head))
        m = re.search(r'(\d\d)\.(\d\d)\.(\d\d) (\d\d:\d\d:\d\d)', str(sh.row(4)[0].value))
        if not m:
            raise ValueError('%s / %s: no generation stamp' % (os.path.basename(path), sh.name))
        stamps.append('20%s-%s-%s %s' % (m.group(3), m.group(2), m.group(1), m.group(4)))
        group = ''
        for r in range(HEADER_ROW + 1, sh.nrows):
            row = [c.value for c in sh.row(r)]
            code = str(row[0]).strip()
            if code.endswith('.0'):
                code = code[:-2]
            if code == '':
                group = str(row[1]).strip()
                continue
            if not code.isdigit():
                raise ValueError('%s / %s row %d: bad code %r' % (os.path.basename(path), sh.name, r, code))
            out[code] = {
                'sheet': sh.name, 'group': group, 'name': str(row[1]).strip(),
                'quality': str(row[2]).strip(), 'price': num(row[3]), 'avail': str(row[4]).strip(),
            }
    return out, stamps


def parse_xml(path):
    root = ET.parse(path).getroot()
    rate = None
    for c in root.iter('currency'):
        if c.get('id') == 'USD':
            rate = float(c.get('rate'))
    cats = {c.get('id'): (c.text or '', c.get('parentId')) for c in root.iter('category')}

    def cpath(i):
        parts, seen = [], set()
        while i and i not in seen:
            seen.add(i)
            name, parent = cats.get(i, ('?', None))
            parts.append(name.strip())
            i = parent
        return ' > '.join(reversed(parts))

    rows = {}
    for o in root.iter('offer'):
        code = (o.findtext('vendorCode') or '').strip()
        if not code:
            continue
        rows[code] = {
            'stock': (o.findtext('stock_quantity') or '').strip(),
            'vendor': (o.findtext('vendor') or '').strip(),
            'category': cpath((o.findtext('categoryId') or '').strip()),
            'price_uah': (o.findtext('price') or '').strip(),
            'url': (o.findtext('url') or '').strip(),
            'name': (o.findtext('name') or '').strip(),
            'pictures': '|'.join((p.text or '').strip() for p in o.findall('picture')),
        }
    return rows, rate, root.get('date')


def clean(s):
    return str(s).replace('\t', ' ').replace('\r', ' ').replace('\n', ' ')


def main():
    args = dict(a[2:].split('=', 1) if '=' in a else (a[2:], True) for a in sys.argv[1:] if a.startswith('--'))
    base = args.get('base')
    if not base:
        sys.exit('--base is required')
    base = os.path.abspath(base)
    sys.path.insert(0, os.path.join(base, 'pylib'))
    for d in ('src', 'archive', 'current'):
        os.makedirs(os.path.join(base, d), exist_ok=True)
    state_path = os.path.join(base, 'state.json')
    state = json.load(open(state_path)) if os.path.exists(state_path) else {}
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    changed = []
    for name, url in SOURCES.items():
        try:
            lm = curl(url, head=True, timeout=60)[0].get('last-modified', '')
        except Exception as e:
            log(base, '%s HEAD failed: %s' % (name, e))
            continue
        if not args.get('force') and lm and state.get(name) == lm and os.path.exists(os.path.join(base, 'src', name)):
            log(base, '%s unchanged (Last-Modified %s)' % (name, lm))
            continue
        try:
            data = curl(url)[1]
        except Exception as e:
            log(base, '%s download failed: %s' % (name, e))
            continue
        tmp = os.path.join(base, 'src', name + '.new')
        write_atomic(tmp, data, 'wb')
        try:  # validate before replacing the last good copy
            if name.endswith('.xls'):
                rows, _ = parse_xls(tmp, TS2000 if '2000' in name else TS500)
            else:
                rows, rate, _ = parse_xml(tmp)
                if not rate:
                    raise ValueError('no USD rate')
            if len(rows) < MIN_CODES:
                raise ValueError('only %d codes' % len(rows))
        except Exception as e:
            log(base, '%s REJECTED (Last-Modified %s): %s' % (name, lm, e))
            os.remove(tmp)
            continue
        os.replace(tmp, os.path.join(base, 'src', name))
        if name.endswith('.xls'):
            write_atomic(os.path.join(base, 'archive', '%s_%s' % (stamp, name)), data, 'wb')
        state[name] = lm
        changed.append(name)
        log(base, '%s downloaded (Last-Modified %s, %d bytes, %d codes)' % (name, lm, len(data), len(rows)))

    write_atomic(state_path, json.dumps(state, indent=1))
    if not changed and not args.get('force') and os.path.exists(os.path.join(base, 'current', 'meta.json')):
        return

    src = lambda n: os.path.join(base, 'src', n)
    if not all(os.path.exists(src(n)) for n in SOURCES):
        log(base, 'conversion skipped: not all sources are present')
        sys.exit(1)
    p500, st500 = parse_xls(src('price500.xls'), TS500)
    p2000, st2000 = parse_xls(src('price2000.xls'), TS2000)
    xml, rate, xml_date = parse_xml(src('mc500.xml'))

    lines = ['code\tsheet\tgroup\tname\tquality\tp500\tp2000\tavail500\tavail2000']
    for code in sorted(set(p500) | set(p2000), key=int):
        a, b = p500.get(code, {}), p2000.get(code, {})
        r = a or b
        lines.append('\t'.join(clean(x) for x in [
            code, r['sheet'], r['group'], r['name'], r['quality'],
            '' if a.get('price') is None else '%.2f' % a['price'],
            '' if b.get('price') is None else '%.2f' % b['price'],
            a.get('avail', ''), b.get('avail', '')]))
    write_atomic(os.path.join(base, 'current', 'prices.tsv'), '\n'.join(lines) + '\n')

    lines = ['code\tstock\tvendor\tcategory\tprice_uah\turl\tname\tpictures']
    for code in sorted(xml, key=lambda c: (len(c), c)):
        x = xml[code]
        lines.append('\t'.join(clean(v) for v in [code, x['stock'], x['vendor'], x['category'], x['price_uah'],
                                                   x['url'], x['name'], x['pictures']]))
    write_atomic(os.path.join(base, 'current', 'xml.tsv'), '\n'.join(lines) + '\n')

    meta = {
        'converted_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'price500_generated': min(st500), 'price2000_generated': min(st2000),
        'xml_date': xml_date, 'usd_rate': rate,
        'codes_price500': len(p500), 'codes_price2000': len(p2000), 'codes_xml': len(xml),
        'last_modified': state,
    }
    write_atomic(os.path.join(base, 'current', 'meta.json'), json.dumps(meta, ensure_ascii=False, indent=1))
    log(base, 'converted: p500 %d (%s), p2000 %d (%s), xml %d (%s, USD %.2f)' % (
        len(p500), meta['price500_generated'], len(p2000), meta['price2000_generated'], len(xml), xml_date, rate))


if __name__ == '__main__':
    main()
