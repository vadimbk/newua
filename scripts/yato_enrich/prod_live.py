#!/usr/bin/env python3
"""prod_live.py <work dir> [cards, 90] [seed]: prod pages RU and UK against plan.json: 200, language, name, text, photos, attribute values, no kit or purpose rows. Disabled cards are skipped."""
import collections, html, json, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
K = int(sys.argv[3]) if len(sys.argv) > 3 else 5; W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 90; P = json.load(open(W + '/plan.json')); L = json.load(open(W + '/ls_now.json'))['cards']; ST = json.load(open(W + '/prod_0.json'))['cards']; U = {}
for x in open(W + '/urls_prod.tsv'): p, l, k = x.rstrip('\n').split('\t'); U[p, l] = k
random.seed(K); ids = random.sample([p for p in P['cards'] if ST[p]['status'] == '1' and (p, '2') in U and (p, '3') in U], N); n = lambda s: re.sub(r'\s+', '', html.unescape(html.unescape(re.sub(r'<[^>]+>', '', html.unescape(html.unescape(s or ''))))))
def go(x):
    p, l = x; r = subprocess.run(['curl', '-sk', '--compressed', '-m', '50', '-w', '\n%{http_code}', '--resolve', 'radio-shop.com.ua:443:127.0.0.1', '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'https://radio-shop.com.ua/' + ('uk/' if l == '3' else '') + U[x]], capture_output=True, text=True, errors='replace').stdout
    e = [] if r[-3:] == '200' else ['code ' + r[-3:]]; t = n(re.sub(r'<script.*?</script>', '', r, flags=re.S)); c = L[p]; s = P['cards'][p]['set']; nm = s['text'][l].get('name', P['cards'][p]['before']['text'][l]['name'])
    if re.findall(r'<html[^>]* lang="(\w+)', r)[:1] != [{'2': 'ru', '3': 'uk'}[l]]: e.append('language')
    if n(nm) not in t: e.append('name')
    if n(c['text'][l]['description'])[:250] not in t: e.append('text')
    for i in [c['image']] + [i[1] for i in c['images']]:
        if i and re.sub(r'\.\w+$', '', i).split('/')[-1] not in r: e.append('photo ' + i); break
    m = [v[l] for v in (c['attrs'] or {}).values() if n(v[l]) not in t]
    if m: e.append('%d attribute values: %s' % (len(m), m[0][:50]))
    if re.search(r'<td[^>]*>\s*(?:<[^>]+>\s*)*(?:Назначение|Призначення|Комплектация|Комплектація)\s*(?:<[^>]+>\s*)*</td>', r): e.append('kit or purpose row')
    if re.search(r'(?:Warning|Notice|Fatal error)</b>', r): e.append('php message')
    return p, l, U[x], e
with ThreadPoolExecutor(8) as ex: R = list(ex.map(go, [(p, l) for p in ids for l in '23']))
b = [r for r in R if r[3]]; print(len(R), 'pages, bad', len(b), dict(collections.Counter(x.split()[0] for r in b for x in r[3]))); print(*b[:12], sep='\n')
