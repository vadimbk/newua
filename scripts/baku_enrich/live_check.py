#!/usr/bin/env python3
"""live_check.py <work dir> [cards] [ls|prod] [k/n] (part k of n, run the parts at the same time, 2 parts of 3 threads at most): product pages RU and UK of ls (https://127.0.0.1:4443, Host ls.radio-shop.com.ua, text/html in Accept):
200, <html lang>, the first words of the new text, an attribute value of content.json, the new main photo, "gtin"/"mpn" in the JSON-LD."""
import json, random, re, subprocess, sys, html
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 40; PROD = len(sys.argv) > 3 and sys.argv[3] == "prod"   # prod: https://radio-shop.com.ua resolved to 127.0.0.1
C = json.load(open(W + '/content.json'))
ACC = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8'
q = open(W + ('/slugs_prod.tsv' if PROD else '/slugs_ls.tsv')).read()   # slugs.php
U = {}
for l in q.splitlines():
    p, lang, k = l.split('\t'); U[(p, lang)] = k
MPN = {l.split('\t')[0] for l in open(W + '/gtin/plan.tsv')}; EAN = {}
random.seed(22); ids = random.sample(sorted(C), min(N, len(C))); K, M = map(int, sys.argv[4].split('/')) if len(sys.argv) > 4 else (0, 1); ids = ids[K::M]
def get(job):
    p, lang = job; url = ('/uk/' if lang == '3' else '/') + U[(p, lang)]
    cmd = ['curl', '-sk', '-m', '60', '--resolve', 'radio-shop.com.ua:443:127.0.0.1', 'https://radio-shop.com.ua' + url] if PROD else ['curl', '-sk', '-m', '60', '-H', 'Host: ls.radio-shop.com.ua', 'https://127.0.0.1:4443' + url]
    r = subprocess.run(cmd[:4] + ['-H', 'Accept: ' + ACC, '-w', '\n%{http_code}'] + cmd[4:], capture_output=True, text=True).stdout
    body, code = r.rsplit('\n', 1); t = html.unescape(body); c = C[p]; bad = []
    if code != '200': bad.append('http ' + code)
    lg = re.search(r'<html[^>]*lang="([a-z]+)', body)
    if not lg or lg.group(1) != ('uk' if lang == '3' else 'ru'): bad.append('lang ' + (lg.group(1) if lg else '?'))
    first = re.sub(r'<[^>]+>', '', c['desc'][lang])[:60]
    if first not in re.sub(r'<[^>]+>', '', t): bad.append('text')
    if c['attrs'] and c['attrs'][0][2 if lang == '2' else 3] not in t: bad.append('attr ' + c['attrs'][0][0])
    if c['main'] and c['main'].rsplit('/', 1)[-1].rsplit('.', 1)[0] not in body: bad.append('main photo')
    ld = ' '.join(re.findall(r'<script type="application/ld\+json">(.*?)</script>', body, re.S))
    if p in MPN and '"mpn"' not in ld: bad.append('no mpn')
    if p in EAN and EAN[p] not in ld: bad.append('no gtin')
    return p, lang, url, bad
with ThreadPoolExecutor(3) as ex: R = list(ex.map(get, [(p, l) for p in ids for l in ('2', '3')]))
bad = [r for r in R if r[3]]
print(len(R), 'pages,', len(bad), 'with remarks')
for r in bad: print(r)
