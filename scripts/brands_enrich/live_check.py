#!/usr/bin/env python3
"""live_check.py <content.json> [...]: open every written card on ls (UK and RU, Accept text/html) and look for one new attribute
value, the first words of a new text and the new photo files. Prints the cards where something is missing."""
import json, sys, re, html, subprocess, os, concurrent.futures as cf
HOST = os.environ.get('HOST', 'ls.radio-shop.com.ua'); BASE = os.environ.get('BASE', 'https://127.0.0.1:4443')  # prod: HOST=radio-shop.com.ua BASE=https://127.0.0.1
H = ['-H', 'Host: ' + HOST, '-H', 'Accept: text/html']
def get(url):
    return subprocess.run(['curl', '-sk', '-L', '--max-time', '60'] + H + [BASE + url], capture_output=True, text=True).stdout
def norm(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s)))
C = {}
for f in sys.argv[1:]:
    C.update(json.load(open(f)))
def check(pid):
    c = C[pid]; bad = []
    for lg, path, li in (('uk', '/index.php?route=product/product&product_id=%s' % pid, 3), ('ru', '/ru/index.php?route=product/product&product_id=%s' % pid, 2)):
        page = get(path); t = norm(page)
        if len(page) < 5000:
            bad.append(lg + ' short page'); continue
        for a in c.get('attrs', [])[:3]:
            v = norm(a[2 if li == 2 else 3]).strip()
            if v and v not in t:
                bad.append('%s attr %s=%s' % (lg, a[0], v[:40]))
        d = c.get('desc', {}).get(str(li))
        if d:
            w = norm(d).strip()[:60]
            if w not in t:
                bad.append(lg + ' text: ' + w[:40])
        for x in c.get('extra', []):
            if x.split('/')[-1].split('.')[0] not in page:
                bad.append(lg + ' photo ' + x)
    return pid, bad
with cf.ThreadPoolExecutor(6) as ex:
    res = list(ex.map(check, list(C)))
bad = [r for r in res if r[1]]
print('cards', len(res), 'with problems', len(bad))
for p, b in bad[:40]:
    print(p, b[:4])
