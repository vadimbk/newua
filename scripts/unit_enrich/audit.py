#!/usr/bin/env python3
"""audit.py <dir> <cards.json>: is every fact in the attribute block? 1) rows of the maker (facts.json) whose numbers are not in the
attributes, 2) "name: value" lines, spec headings and tables left in the description, 3) unreadable attribute values."""
import json, re, sys, html, collections
D, CF = sys.argv[1:3]; F = json.load(open(f'{D}/facts.json')); C = json.load(open(CF))
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace('\xa0', ' ')).strip()
def nums(s):
    s = re.sub(r'(?<=\d),(?=\d)', '.', s); s = re.sub(r'(?<=\d) (?=\d{3}(?!\d))', '', s); return [float(x) for x in re.findall(r'\d+(?:\.\d+)?', s)]
def ennums(s): return [float(x) for x in re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d{3}\b)', '', s))]
def near(x, on): return any(abs(x * k - y) <= 1e-3 * max(abs(y), 1e-9) for k in (1, 1000, .001, 1e6, 1e-6, 10, .1, 100, .01) for y in on)
n = collections.Counter(); R = {}
for p, c in C.items():
    a = c['a'] or {}; at = {v['2'][0]: v['2'][1] for v in a.values() if '2' in v}; on = nums(' ; '.join(f'{k} {v}' for k, v in at.items())); r = {'miss': [], 'kv': [], 'heads': [], 'table': 0, 'n': len(at)}
    for x, y in (F[p]['rows'] if p in F else []):
        if '\u00b0F' in y and '\u00b0C' not in y or re.search('accessor|\u00b0F', x, re.I): continue
        q = [z for z in ennums(y) if z]
        if q:
            n['maker rows'] += 1
            if sum(near(z, on) for z in q) / len(q) < .75: r['miss'].append([x, y]); n['maker rows missing'] += 1
    for l in '23':
        t = html.unescape(c['d'][l]['description'])
        li = [un(z) for z in re.findall(r'<li[^>]*>(.*?)</li>', t, flags=re.S)]
        if l == '2':
            r['kv'] = [z for z in li if re.match(r'^[^:]{2,70}:\s*\S', z)]; r['li'] = len(li)
            r['heads'] = [un(h) for h in re.findall(r'<(?:h\d|strong|b)[^>]*>(.*?)</(?:h\d|strong|b)>', t, flags=re.S) if re.search('характерист|параметр|спецификац', un(h), re.I) and len(un(h)) < 90]
            r['table'] = t.count('<table')
        else: r['li_uk'] = len(li)
    if r['li'] != r['li_uk']: n['lists differ'] += 1
    for k in ('miss', 'kv', 'heads', 'table'): n['cards with ' + k] += bool(r[k])
    R[p] = r
json.dump(R, open(f'{D}/audit.json', 'w'), ensure_ascii=False); print(json.dumps(n, indent=1))
