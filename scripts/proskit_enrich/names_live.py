#!/usr/bin/env python3
"""names_live.py <work dir>: H1 and brand of the renamed cards, 301 of the retired duplicates, ls and prod, RU and UK."""
import html, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; U = {}
for x in open(W + '/urls_prod.tsv'): p, l, k = x.rstrip('\n').split('\t'); U[p, l] = k
u = lambda s: html.unescape(html.unescape(s)); n = lambda s: re.sub(r'\s+', ' ', u(re.sub('<[^>]+>', '', s))).strip()
J = json.load(open(W + '/names/names_prod.json')); N = {(str(r['pid']), str(r['l'])): u(r['new']['name']) for r in J['desc'] if 'name' in r['new']}
B = {'7792607': 'Miniware', '7792649': 'ST-series', '869314': '\u041a\u0438\u0442\u0430\u0439', '869321': '\u041a\u0438\u0442\u0430\u0439'}
def get(site, l, k, more=()):
    c = ['curl', '-sk', '--compressed', '-m', '40', '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', *more]; pre = 'uk/' if l == '3' else ''
    c += ['--resolve', 'radio-shop.com.ua:443:127.0.0.1', 'https://radio-shop.com.ua/' + pre + k] if site == 'prod' else ['-H', 'Host: ls.radio-shop.com.ua', 'https://127.0.0.1:4443/' + pre + k]
    return subprocess.run(c, capture_output=True, text=True, errors='replace').stdout
def name(x):
    site, (p, l) = x; r = get(site, l, U[p, l]); h = [n(q) for q in re.findall(r'<h1[^>]*>(.*?)</h1>', r, re.S)]; e = []
    if (p, l) in N and N[p, l] not in h: e.append('H1 %s, wanted %s' % (h, N[p, l]))
    if p in B and not re.search(r'manufacturer|brand', r) or p in B and B[p] not in n(r): e.append('no brand ' + B[p])
    return site, p, l, e
K = [(s, k) for s in ('ls', 'prod') for k in sorted(set(N) | {(p, l) for p in B for l in '23'})]
with ThreadPoolExecutor(8) as ex: R = list(ex.map(name, K))
print(len(R), 'pages, bad', sum(1 for r in R if r[3])); print(*[r for r in R if r[3]][:15], sep='\n')
for s in ('ls', 'prod'):
    for p in ('871559', '871606'):
        for l in '23': print(s, p, l, re.findall(r'(?im)^(HTTP\S* \d+|location: \S+)', get(s, l, U[p, l], ('-D', '-', '-o', '/dev/null'))))
