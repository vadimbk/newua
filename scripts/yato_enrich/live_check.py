#!/usr/bin/env python3
"""live_check.py <work dir> [cards, 40] [ls|prod] [k/n]: pages of the shop, RU and UK, against content.json: text, attributes, photos, page language.
text/html stays in Accept: with an image-only Accept the language module skips /uk/ and LSCache then keeps the Russian page there."""
import html, json, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 40; PROD = len(sys.argv) > 3 and sys.argv[3] == 'prod'
C = json.load(open(W + '/content.json')); S = {}; NF = json.load(open('save/yato_20261221/names_fix.json'))
for x in open(W + ('/urls_prod.tsv' if PROD else '/urls_ls.tsv')): p, l, k = x.rstrip('\n').split('\t'); S.setdefault(p, {})[l] = k
only = len(sys.argv) > 6  # only renamed cards
random.seed(int(sys.argv[5]) if len(sys.argv) > 5 else 8); ids = random.sample([p for p in S if p in C and (not only or p in NF)], N); K, M = map(int, sys.argv[4].split('/')) if len(sys.argv) > 4 else (0, 1); ids = [p for i, p in enumerate(ids) if i % M == K]; norm = lambda s: re.sub(r'\s+', '', html.unescape(html.unescape(re.sub(r'<[^>]+>', '', s))))
def go(x):
    p, l = x; pre = 'uk/' if l == '3' else ''; a = C[p]
    c = ['curl', '-sk', '--compressed', '-m', '40', '-w', '\n%{http_code}', '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8']
    c += ['--resolve', 'radio-shop.com.ua:443:127.0.0.1', 'https://radio-shop.com.ua/' + pre + S[p][l]] if PROD else ['-H', 'Host: ls.radio-shop.com.ua', 'https://127.0.0.1:4443/' + pre + S[p][l]]
    r = subprocess.run(c, capture_output=True, text=True, errors='replace').stdout; t = norm(re.sub(r'<script.*?</script>', '', r, flags=re.S)); miss = []
    for i in [a['main']] + a['extra']:
        if i and re.sub(r'\.\w+$', '', i).split('/')[-1] not in r: miss.append(i)
    if a['desc'] and norm(a['desc'][l])[:200] not in t: miss.append('TEXT')
    if p in NF and l in NF[p] and norm(NF[p][l][1]) not in t: miss.append('NAME')
    if p in NF and l in NF[p] and norm(NF[p][l][0]) in norm(r) and norm(NF[p][l][0]) not in norm(NF[p][l][1]): miss.append('OLD NAME')
    lang = re.findall(r'<html[^>]* lang="(\w+)', r)
    if lang[:1] != [{'2': 'ru', '3': 'uk'}[l]]: miss.append('LANG %s' % lang[:2])
    k = [v for v in a['attrs'] if norm(v[2 if l == '2' else 3]) not in t]
    if k: miss.append('%d attrs: %s' % (len(k), k[0][:2]))
    return c[-1], r[-3:], miss, 'warn' if re.search(r'(Warning|Notice|Fatal error)</b>', r) else ''
with ThreadPoolExecutor(6) as ex: R = list(ex.map(go, [(p, l) for p in ids for l in ('2', '3') if l in S[p]]))
b = [r for r in R if r[1] != '200' or r[2] or r[3]]; print(len(R), 'page loads, bad', len(b)); print(*b[:12], sep='\n')
