#!/usr/bin/env python3
"""series_check.py: a fact of the series text that only some cards of the series have (inches, small numbers): S, how many cards, first card, what"""
import json, re, html
C = {}; A = {}
for w in ('yato', 'vorel'): C.update(json.load(open('save/%s_20261221/content.json' % w))); A.update(json.load(open('save/%s_20261221/before_ls_dump.json' % w)))
I = json.load(open('save/yato_20261221/txt/index.json')); n = 0; strip = lambda s: re.sub('<[^>]+>', ' ', html.unescape(html.unescape(s)))
for s, x in I.items():
    if len(x['cards']) < 2: continue
    out = []
    for p in x['cards']:
        t = strip(C[p]['desc']['2']); t = re.sub(r'(?:YT|YG|VOREL|FLO|FALA|LUND|STHOR|STEELY|YATO)[ -]\S+', ' ', t); h = ' '.join(a[0] + ' ' + a[2] for a in C[p]['attrs']) + ' ' + strip(A[p]['name']['2'] + ' ' + A[p]['desc']['2'])
        inch = set(re.findall('(?<![\\d/])(\\d(?:/\\d+)?)\\s*(?:"|\u0434\u044e\u0439\u043c)', t)); b = [i for i in inch if not re.search(r'(?<![\d/])' + re.escape(i) + r'(?![\d/])', h)]
        num = [z.replace(',', '.') for z in re.findall(r'(?<![\w/,.-])(\d+(?:,\d+)?)(?![\d/"])', t)]; hv = [float(z.replace(',', '.')) for z in re.findall(r'\d+(?:[.,]\d+)?', h)]
        b += [z for z in num if float(z) > 1 and not any(abs(float(z) * m - v) <= .02 * v for v in hv for m in (1, 10, .1, 1000, .001))]
        if b: out.append((p, b))
    if out and len(out) < len(x['cards']): n += 1; print(s, len(out), 'of', len(x['cards']), *out[0], '|', A[out[0][0]]['name']['2'][:60])
print(n)
