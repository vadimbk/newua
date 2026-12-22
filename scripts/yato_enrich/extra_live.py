#!/usr/bin/env python3
"""extra_live.py <work dir> [cards] [ls|prod]: pages of the shop after extra_fix.py, RU and UK: the block "Дополнительные характеристики" with the
parameter names of content.json, the block "Дополнительные функции" with its items, no old list row. text/html stays in Accept (an image-only
Accept makes LSCache keep the Russian page under /uk/)."""
import html, json, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 40; PROD = len(sys.argv) > 3 and sys.argv[3] == 'prod'
C = json.load(open(W + '/content.json')); U = {}
for x in open(W + ('/urls_prod.tsv' if PROD else '/urls_ls.tsv')): p, l, k = x.rstrip('\n').split('\t'); U.setdefault(p, {})[l] = k
random.seed(22); ids = random.sample(sorted(p for p in C if p in U), min(N, len(U)))
norm = lambda s: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', s)))).lower()
def go(x):
    p, l = x; c = C[p]; pre = 'uk/' if l == '3' else ''
    cmd = ['curl', '-sk', '--compressed', '-m', '40', '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8']
    cmd += ['--resolve', 'radio-shop.com.ua:443:127.0.0.1', 'https://radio-shop.com.ua/' + pre + U[p][l]] if PROD else ['-H', 'Host: ls.radio-shop.com.ua', 'https://127.0.0.1:4443/' + pre + U[p][l]]
    t = norm(re.sub(r'<script.*?</script>', '', subprocess.run(cmd, capture_output=True, text=True, errors='replace').stdout, flags=re.S)); miss = []
    ext = [a for a in c['attrs'] if len(a) > 4]; i = 0 if l == '2' else 1
    if ext and ('дополнительные характеристики' if l == '2' else 'додаткові характеристики') not in t: miss.append('ext block')
    miss += ['name ' + a[i] for a in ext if norm(a[i]).strip() not in t]
    if ['Функции', 'Функції'] in c['del']:
        h = 'дополнительные функции' if l == '2' else 'додаткові функції'
        if h not in t: miss.append('func block')
    if re.search(r'характеристики [^|]{0,80}: [^;]{1,40}; [^:]{1,80}: ', t) and ext and len(ext) > 1 and norm(ext[0][2 + i]).strip() + '; ' in t: miss.append('old list')
    return p, l, miss
with ThreadPoolExecutor(8) as e: R = list(e.map(go, [(p, l) for p in ids for l in '23']))
bad = [r for r in R if r[2]]; print(len(R), 'pages,', len(bad), 'with misses'); [print(*b) for b in bad[:20]]
