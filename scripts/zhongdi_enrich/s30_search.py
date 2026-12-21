#!/usr/bin/env python3
"""s30_search.py <out dir>: shop search pages (prom.ua, wst.in.ua, yandex images) for the cards without an outside source; prints titles and links that hold the model code"""
import html, os, re, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
O = sys.argv[1]; UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
Q = [l.rstrip('\n').split('\t') for l in open(os.path.join(O, 'q.tsv'), encoding='utf-8')]  # pid, query, regular expression of the code
S = {'prom': 'https://prom.ua/ua/search?search_term=%s', 'wst': 'https://wst.in.ua/index.php?route=product/search&search=%s', 'ya': 'https://yandex.com/images/search?text=%s'}
def go(x):
    (pid, q, rx), s = x; f = '%s/%s_%s_%s.html' % (O, s, pid, re.sub(r'\W+', '_', q)[:30])
    if not os.path.exists(f) or os.path.getsize(f) < 3000: subprocess.run(['curl', '-sL', '--compressed', '-m', '25', '-A', UA, '-o', f, S[s] % urllib.parse.quote(q)])
    t = html.unescape(html.unescape(open(f, encoding='utf-8', errors='replace').read())) if os.path.exists(f) else ''; r = {}
    if s == 'ya':
        for m in re.finditer(r'"(?:title|text)":"([^"]{8,160})"[^{}]{0,400}?"(?:url|domain)":"([^"]+)"', t):
            if re.search(rx, m[1], re.I): r[m[2][:140]] = m[1]
        for m in re.finditer(r'"url":"(https?://[^"]+)"[^{}]{0,600}?"title":"([^"]{8,160})"', t):
            if re.search(rx, m[2], re.I): r[m[1][:140]] = m[2]
    else:
        for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', t, re.S):
            n = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', m[2])).strip()
            if 8 < len(n) < 220 and re.search(rx, n, re.I): r[urllib.parse.urljoin('https://prom.ua' if s == 'prom' else 'https://wst.in.ua', m[1])[:170]] = n
        for m in re.finditer(r'"name(?:ForCatalog)?":"([^"]{8,200})"[^{}]{0,800}?"urlText":"([^"]+)"', t):
            if s == 'prom' and re.search(rx, m[1], re.I): r['urlText ' + m[2]] = m[1]
    return pid, s, len(t), list(r.items())[:6]
with ThreadPoolExecutor(9) as ex:
    for p, s, n, r in ex.map(go, [(q, s) for q in Q for s in S]):
        print('##', p, s, n, 'found', len(r)); [print('  ', b[:110], '|', a) for a, b in r]
