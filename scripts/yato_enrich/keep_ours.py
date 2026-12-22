#!/usr/bin/env python3
"""keep_ours.py <work dir>: after final_attrs.py for cards enriched from the OLD yato.com pages (2026-12-22). Those pages are older and poorer
than our cards ("полиэстер" for "65% полиэстер, 35% хлопок", "серый" for "черно-серый", "28 db" for "28 дБ"), so here our value stays unless the
maker's value holds ours whole (richer). Also the unit of the name is not repeated in the value ("Количество в наборе, шт" = "9 шт" -> "9").
Rewrites attrs_final.json and attr_plan.json in place; prints every change."""
import html, json, re, sys
W = sys.argv[1]; A = json.load(open(W + '/before_ls_dump.json')); F = json.load(open(W + '/attrs_final.json')); P = json.load(open(W + '/attr_plan.json'))
d = lambda s: html.unescape(html.unescape(s or '')).strip()
nv = lambda s: re.sub(r'[\s."\'%]', '', d(s).lower().replace(',', '.'))
def unit(name, v):
    m = re.search(r', ([^,]+)$', name)
    return re.sub(r'\s*' + re.escape(m.group(1)) + r'\.?$', '', v) if m and re.fullmatch(r'[\d.,\s~x/\-]+\s*' + re.escape(m.group(1)) + r'\.?', v) else v
n = 0
for i, rows in F.items():
    by = {}
    for a in A[i]['attrs']: by.setdefault(a[0], {})[a[1]] = (d(a[2]), d(a[3]))
    our = {v['2'][0]: {'2': v['2'][1], '3': v['3'][1]} for v in by.values() if '2' in v and '3' in v}
    for r in rows:
        o = our.get(r[0])
        if o and '2' in o and '3' in o and nv(o['2']) != nv(r[2]) and nv(o['2']) not in nv(r[2]):
            print(i, r[0], '|', r[2], '->', o['2']); r[2], r[3] = o['2'], o['3']; n += 1
        for k in (2, 3):
            x = unit(r[k - 2], r[k])
            if x != r[k]: print(i, r[k - 2], '|', r[k], '->', x); r[k] = x; n += 1
    one = [r for r in rows if r[0].startswith('Количество в наборе') and r[2] == '1']   # "1 szt." of a single tool is no fact
    if one: print(i, 'drop', one[0][0], '= 1'); rows[:] = [r for r in rows if r not in one]; n += 1
    P[i]['attrs'] = rows
json.dump(F, open(W + '/attrs_final.json', 'w'), ensure_ascii=False); json.dump(P, open(W + '/attr_plan.json', 'w'), ensure_ascii=False)
print(n, 'values changed')
