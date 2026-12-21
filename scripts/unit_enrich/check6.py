#!/usr/bin/env python3
"""check6.py <pass dir> <db> [state.json]: checks before (sim.json) or after the write: numbers of the live card that are lost, languages, markup."""
import json, re, sys, html, collections
from strict import nums, near
PD, DB = sys.argv[1:3]; A = json.load(open(f'{PD}/cards_{DB}.json')); B = json.load(open(sys.argv[3] if len(sys.argv) > 3 else f'{PD}/sim.json')); n = collections.Counter(); lost = []
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace('\xa0', ' ')).strip()
def full(c, l): return un(c['d'][l]['description']) + ' ; ' + ' ; '.join(v[l][0] + ' ' + v[l][1] for v in (c['a'] or {}).values() if l in v)
for p in A:
    a, b = A[p], B[p]; aa, ba = a['a'] or {}, b['a'] or {}; n['attributes before'] += len(aa); n['attributes after'] += len(ba); n['cards with fewer attributes'] += len(ba) < len(aa); n['cards without attributes'] += not ba
    for v in ba.values():
        r, u = v.get('2', ['', ''])[1], v.get('3', ['', ''])[1]
        if not r.strip() or not u.strip(): n['one language only'] += 1
        if re.search('[<>]', r + u): n['markup in a value'] += 1
        if re.search('[іїєґ]', r) : n['uk letters in ru'] += 1; print('RU?', p, v['2'][0], r[:80])
        if re.search('[ыэъё]', u): n['ru letters in uk'] += 1; print('UK?', p, v['3'][0], u[:80])
    for l in '23':
        t = html.unescape(b['d'][l]['description']); n['empty text'] += len(un(t)) < 60 and len(un(a['d'][l]['description'])) >= 60
        for q in ('ul', 'ol', 'li', 'p', 'h2', 'h3', 'table', 'span', 'strong', 'div'):
            if len(re.findall(f'<{q}[ >]', t)) != len(re.findall(f'</{q}>', t)) and len(re.findall(f'<{q}[ >]', html.unescape(a['d'][l]['description']))) == len(re.findall(f'</{q}>', html.unescape(a['d'][l]['description']))): n['tags broken ' + q] += 1; print('TAG', p, l, q)
        x, y = nums(re.sub(r'-?[\d.,]+\s*(?:\u00b0F|\u2109|\u00baF)', '', full(a, l))), nums(full(b, l)); z = [q for q in x if q > 3 and not near(q, y)]
        if z and l == '2': lost.append((len(z), p, a['d']['2']['name'][:50], z[:12]))
print(dict(n)); lost.sort(reverse=True); print(len(lost), 'cards lose numbers'); [print(*x) for x in lost[:60]]
