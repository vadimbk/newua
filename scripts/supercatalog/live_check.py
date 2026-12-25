#!/usr/bin/env python3
"""live_check.py <dir with content.json and slugs.tsv> <ls|prod>: every card RU and UK: 200, <html lang>, all new attribute values, all new text pieces, new photos."""
import html, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, PROD = sys.argv[1], sys.argv[2] == 'prod'; C = json.load(open(W + '/content.json')); D = json.load(open(W + '/dump.json'))
U = {(p, l): k for p, l, k in (x.rstrip('\n').split('\t') for x in open(W + '/slugs.tsv'))}
ACC = 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8'
flat = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(html.unescape(s))))
def get(j):
    p, l = j; u = ('/uk/' if l == '3' else '/') + U[j]
    h = ['--resolve', 'radio-shop.com.ua:443:127.0.0.1', 'https://radio-shop.com.ua' + u] if PROD else ['-H', 'Host: ls.radio-shop.com.ua', 'https://127.0.0.1:4443' + u]
    b, code = subprocess.run(['curl', '-sk', '-m', '60', '-H', ACC, '-w', '\n%{http_code}'] + h, capture_output=True, text=True).stdout.rsplit('\n', 1); t = flat(b); bad = []
    if code != '200': bad.append('http ' + code)
    m = re.search(r'<html[^>]*lang="([a-z]+)', b)
    if not m or m.group(1) != ('uk' if l == '3' else 'ru'): bad.append('lang')
    for a in C[p]['attrs']:
        for x in (a[int(l) - 2], a[int(l)]):
            if flat(x) not in t: bad.append('attr ' + x)
    if C[p]['desc']:
        for s in re.findall(r'>([^<>]{4,})<', C[p]['desc'][l]):
            if flat(s).strip() not in t: bad.append('text ' + s[:50])
    for x in C[p]['extra']:
        if x.rsplit('/', 1)[-1][:-4] not in b: bad.append('photo ' + x)
    return p, u, bad
with ThreadPoolExecutor(3) as ex: R = list(ex.map(get, [(p, l) for p in C for l in '23' if D[p]['status'] == '1']))
print(len(R), 'pages,', sum(bool(r[2]) for r in R), 'with remarks')
for r in R:
    if r[2]: print(r)
