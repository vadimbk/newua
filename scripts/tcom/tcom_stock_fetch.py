#!/usr/bin/env python3
"""
Technocom (Tcom, our upc EMT-<code>) stock from the two supplier sites. Writes files only, no DB.

  cables.kiev.ua   category listings: 0-5 orange bars and the pack size per code. Bars are counted in PACKS
                   (checked 2026-12-20 on 200 items): 1 = up to 10, 2 = 10-100, 3 = 100-500, 4 = 500-1000, 5 = over 1000.
                   For 2-5 bars the stock written is the lower bound: 10 / 100 / 500 / 1000 packs x pack size.
  tcom-group.com   exact stock for 1-bar codes only: the guest cart marks a row *** when the quantity is above the
                   stock, so bisection finds the number for a whole cart at once. No order is placed, the cart is
                   emptied at the end. If the exact number cannot be read, a 1-bar code gets 1.

Result <base>/stock/stock.tsv: code, bars, pack, qty, source (bars | cart | fallback | none) and stock_meta.json.
The files are replaced only when every sanity check passed.

Run: python3 -I scripts/tcom/tcom_stock_fetch.py --base=save/tcom [--codes=<file>] [--no-cart]
  --codes   file with one code per line: only these 1-bar codes are asked from the cart (see tcom_stock_sync.php codes)
"""
import html
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from urllib.parse import urlencode

CABLES = 'https://cables.kiev.ua/'
TG = 'https://tcom-group.com/'
UA = 'Mozilla/5.0'
MIN_CODES, MIN_IN_STOCK, MIN_CATEGORIES = 6000, 1500, 24   # 7038 / 2502 / 28 on 2026-12-20
BAR_PACKS = {2: 10, 3: 100, 4: 500, 5: 1000}
CART_SIZE = 200
ID_CACHE_HOURS = 20
KOD = '\u041a\u043e\u0434'                                       # "Kod" label
PACK = '\u0412 \u0443\u043f\u0430\u043a\u043e\u0432\u043a\u0435'  # "V upakovke" label
SKIP_TG = r'about|delivery|brands|compare|cooperation|kontakt|blog|news|special|login|account|cart|checkout|wishlist|register|sitemap|^ua$'


def log(msg):
    print(datetime.now().strftime('%H:%M:%S') + ' ' + msg, flush=True)


def curl(url, jar=None, data=None, timeout=240, tries=3):
    cmd = ['curl', '-sS', '--fail', '--compressed', '-m', str(timeout), '-A', UA]
    if jar:
        cmd += ['-b', jar, '-c', jar]
    if data is None:
        cmd += ['-L']
    else:  # without the AJAX header the site answers 301 and the change is lost
        cmd += ['-H', 'X-Requested-With: XMLHttpRequest', '--data-binary', '@-']
        tries = 1
    for n in range(tries):
        p = subprocess.run(cmd + [url], input=(data or '').encode(), capture_output=True)
        if p.returncode == 0:
            return p.stdout.decode('utf-8', 'replace')
        time.sleep(5 * (n + 1))
    raise RuntimeError('curl exit %d %s: %s' % (p.returncode, url, p.stderr.decode('utf-8', 'replace').strip()))


def write_atomic(path, text):
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(path + '.tmp', path)


def parse_listing(page):
    """Yield (code, bars or None, pack) for every card of a cables.kiev.ua listing. None = no bars block on the card."""
    for card in page.split('<div class="product-layout product-list')[1:]:
        m = re.search(r'class="artikul">\s*' + KOD + r':\s*([^<]*?)\s*<', card)
        if not m or not m.group(1):
            continue
        orange, gray = card.count('orange-kol'), card.count('gray-kol')
        p = re.search(PACK + r':&nbsp;([\d.]+)', card)
        pack = int(float(p.group(1))) if p else 1
        yield html.unescape(m.group(1)).strip().upper(), orange if orange + gray == 5 else None, max(pack, 1)


def fetch_bars():
    home = curl(CABLES)
    menu = re.search(r'id="menu".*?</nav>', home, re.S)
    if not menu:
        raise RuntimeError('cables.kiev.ua: menu not found')
    tops = sorted(set(re.findall(r'href="(https://cables\.kiev\.ua/[^"/?]+)"', menu.group(0))))
    if len(tops) < MIN_CATEGORIES:
        raise RuntimeError('cables.kiev.ua: only %d top categories' % len(tops))
    out, clash = {}, set()
    for url in tops:
        rows = list(parse_listing(curl(url + '?limit=3000')))
        if not rows:
            raise RuntimeError('no products in ' + url)
        for code, bars, pack in rows:
            if code in clash or (code in out and out[code] != (bars, pack)):
                clash.add(code)          # two different goods under one code: stock unknown
                bars = None
            out[code] = (bars, pack)
        time.sleep(1)
    if clash:
        log('code used for different goods, skipped: ' + ', '.join(sorted(clash)))
    in_stock = sum(1 for b, _ in out.values() if b)
    log('cables.kiev.ua: %d categories, %d codes, %d in stock' % (len(tops), len(out), in_stock))
    if len(out) < MIN_CODES or in_stock < MIN_IN_STOCK:
        raise RuntimeError('too few codes, the site layout or the session changed')
    return out


def tg_ids(base, codes):
    """Product ids from the cache when it is under ID_CACHE_HOURS old and has every code, otherwise from the site."""
    path = os.path.join(base, 'stock', 'tg_ids.json')
    try:
        if time.time() - os.path.getmtime(path) < ID_CACHE_HOURS * 3600:
            with open(path, encoding='utf-8') as f:
                ids = json.load(f)
            # a few codes exist on cables.kiev.ua only, they must not force a download every time
            if sum(1 for c in codes if c not in ids) <= 5:
                return ids
    except (OSError, ValueError):
        pass
    ids = fetch_tg_ids()
    write_atomic(path, json.dumps(ids, ensure_ascii=False))
    return ids


def fetch_tg_ids():
    """{code: product_id} for the in-stock cards of tcom-group.com."""
    home = curl(TG)
    tops = set()
    for path in re.findall(r'href="(?:https://tcom-group\.com)?/([a-z0-9\-_]+)/?"', home):
        if not re.search(SKIP_TG, path):
            tops.add(path)
    ids = {}
    for path in sorted(tops):
        for card in curl(TG + path + '/?limit=3000').split('class="product-layout')[1:]:
            c = re.search(r'class="product-model">\s*([^<]*?)\s*<', card)
            i = re.search(r"cart\.add\('(\d+)'", card)
            if c and i and 'schema.org/InStock' in card:
                ids[html.unescape(c.group(1)).strip().upper()] = i.group(1)
        time.sleep(1)
    log('tcom-group.com: %d categories, %d codes in stock' % (len(tops), len(ids)))
    if len(ids) < MIN_IN_STOCK:
        raise RuntimeError('tcom-group.com: too few codes')
    return ids


class Cart:
    def __init__(self, jar, codes):
        self.jar, self.codes, self.keys = jar, set(codes), {}

    def url(self, r):
        return TG + 'index.php?route=checkout/cart' + r

    def state(self):
        """{code: (cart key, quantity, marked ***)}"""
        page, out = curl(self.url(''), self.jar), {}
        for m in re.finditer(r'name="quantity\[([^\]]+)\]"[^>]*value="(\d+)"', page):
            row = page[page.rfind('<tr', 0, m.start()):m.start()]
            for cell in re.split(r'<[^>]+>', row):
                cell = html.unescape(cell).strip().upper()
                if cell in self.codes:
                    out[cell] = (m.group(1), int(m.group(2)), '***' in row)
                    break
        return out

    def edit(self, qty):
        curl(self.url('/edit'), self.jar, urlencode({'quantity[%s]' % self.keys[c]: n for c, n in qty.items()}))

    def ask(self, qty):
        self.edit(qty)
        s = self.state()
        bad = [c for c in qty if c not in s or s[c][1] != qty[c]]
        if bad:
            raise RuntimeError('cart change not applied for %d codes: %s' % (len(bad), bad[:5]))
        return {c: s[c][2] for c in qty}


def exact_stock(base, ids, packs):
    """{code: stock} for up to CART_SIZE codes. A code that fails the final check is left out."""
    jar = os.path.join(base, 'stock', 'cart_%d.jar' % os.getpid())
    cart = Cart(jar, packs)
    try:
        for c in packs:
            curl(cart.url('/add'), jar, 'product_id=%s&quantity=1' % ids[c])
            time.sleep(0.1)
        cart.keys = {c: v[0] for c, v in cart.state().items()}
        if not cart.keys:
            raise RuntimeError('empty cart after adding %d codes' % len(packs))
        lo = {c: 0 for c in cart.keys}                         # known available
        hi = {c: packs[c] * 10 * 2 + 1 for c in cart.keys}     # 1 bar = up to 10 packs, x2 margin
        while any(hi[c] - lo[c] > 1 for c in lo):
            q = {c: max((lo[c] + hi[c]) // 2 if hi[c] - lo[c] > 1 else lo[c], 1) for c in lo}
            over = cart.ask(q)
            for c in lo:
                if hi[c] - lo[c] > 1:
                    if over[c]:
                        hi[c] = q[c]
                    else:
                        lo[c] = q[c]
        at = cart.ask({c: max(lo[c], 1) for c in lo})
        above = cart.ask({c: lo[c] + 1 for c in lo})
        good = {c: lo[c] for c in lo if above[c] and at[c] == (lo[c] == 0)}
        log('cart: %d added, %d in cart, %d exact' % (len(packs), len(lo), len(good)))
        return good
    finally:
        try:
            if cart.keys:
                cart.edit({c: 0 for c in cart.keys})
                left = len(cart.state())
                if left:
                    log('WARNING: %d rows left in the guest cart' % left)
        except Exception as ex:
            log('WARNING: cart not emptied: %s' % ex)
        if os.path.exists(jar):
            os.remove(jar)


def main():
    args = dict(a[2:].partition('=')[::2] for a in sys.argv[1:] if a.startswith('--'))
    base = args.get('base')
    if not base or set(args) - {'base', 'codes', 'no-cart'}:
        sys.exit('usage: --base=<dir> [--codes=<file>] [--no-cart]')
    out_dir = os.path.join(base, 'stock')
    os.makedirs(out_dir, exist_ok=True)
    wanted = None
    if args.get('codes'):
        with open(args['codes'], encoding='utf-8') as f:
            wanted = {l.strip().upper() for l in f if l.strip()}
    started = time.time()
    bars = fetch_bars()
    one = sorted(c for c, (b, _) in bars.items() if b == 1 and (wanted is None or c in wanted))
    exact, errors = {}, []
    if one and 'no-cart' not in args:
        try:
            ids = tg_ids(base, one)
            ask = [c for c in one if c in ids]
            log('1-bar codes: %d, found on tcom-group.com: %d' % (len(one), len(ask)))
            for n in range(0, len(ask), CART_SIZE):
                part = ask[n:n + CART_SIZE]
                try:
                    exact.update(exact_stock(base, ids, {c: bars[c][1] for c in part}))
                except Exception as ex:
                    errors.append(str(ex))
        except Exception as ex:
            errors.append(str(ex))
    for ex in errors:
        log('WARNING: exact stock failed, 1-bar codes fall back to 1: ' + ex)
    lines, src = [], {}
    for code in sorted(bars):
        b, pack = bars[code]
        if b is None:
            qty, s = '', 'none'
        elif b == 1:
            qty, s = (exact[code], 'cart') if code in exact else (1, 'fallback')
        else:
            qty, s = BAR_PACKS.get(b, 0) * pack, 'bars'
        src[s] = src.get(s, 0) + 1
        lines.append('%s\t%s\t%d\t%s\t%s\n' % (code, '' if b is None else b, pack, qty, s))
    write_atomic(os.path.join(out_dir, 'stock.tsv'), 'code\tbars\tpack\tqty\tsource\n' + ''.join(lines))
    meta = {'fetched': int(time.time()), 'codes': len(bars), 'one_bar_asked': len(one), 'sources': src, 'errors': errors}
    write_atomic(os.path.join(out_dir, 'stock_meta.json'), json.dumps(meta, indent=1) + '\n')
    log('stock.tsv: %s, %d s' % (src, time.time() - started))


if __name__ == '__main__':
    try:
        main()
    except Exception as ex:
        sys.exit('ERROR: %s' % ex)
