#!/usr/bin/env python3
"""extra_fix.py <dump.json> <out dir>: TOYA cards as they are now (dump.php) -> <out dir>/content.json for toya_enrich.php plan/apply (Vadym 2026-12-22):
  - "Дополнительные характеристики" ("Имя: значение; ...") -> one row per parameter in the group of that name (ext_rows.py); the list row goes;
  - "Функции" -> block "Дополнительные функции" of the description (func_desc.py); the attribute row goes.
A parameter the card has already as an attribute is not written twice: the same value is dropped, another value is listed in report.tsv
and the card keeps its attribute. Read only; report.tsv = what needs an eye (must be empty before apply)."""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ext_rows, func_desc
A = json.load(open(sys.argv[1])); O = sys.argv[2]; os.makedirs(O, exist_ok=True)
d = lambda s: html.unescape(html.unescape(s or '')).replace('\xa0', ' ').strip()
key = lambda s: re.sub(r'[\s,.:;\'"`()/-]+', '', d(s).lower())
C, rep, st = {}, [], {'ext cards': 0, 'ext rows': 0, 'same value dropped': 0, 'func cards': 0}
for i, p in A.items():
    by = {}
    for aid, l, name, text in p['attrs']: by.setdefault(aid, {})[l] = (d(name), d(text))
    ext = next((v for v in by.values() if v.get('2', ('',))[0] == ext_rows.EXT[0]), None)
    fun = next((v for v in by.values() if func_desc.is_func(v.get('2', ('',))[0])), None)
    if not ext and not fun: continue
    c = dict(desc={}, attrs=[], main='', extra=[], **{'del': []})
    if ext:
        if '3' not in ext: rep.append('%s\tlist in one language' % i); continue
        rows = ext_rows.split(ext['2'][1], ext['3'][1])
        if rows is None: rep.append('%s\tlist not split\t%s' % (i, ext['2'][1][:200])); continue
        have = {key(v['2'][0]): v['2'][1] for v in by.values() if '2' in v and v['2'][0] != ext_rows.EXT[0]}
        for r in rows:
            k = key(r[0])
            if k in have:
                if key(have[k]) == key(r[2]): st['same value dropped'] += 1
                else: rep.append('%s\tother value on the card\t%s\tcard: %s\tlist: %s' % (i, r[0], have[k], r[2]))
                continue
            c['attrs'].append(r); st['ext rows'] += 1
        c['del'].append(list(ext_rows.EXT)); st['ext cards'] += 1
    if fun:
        if '3' not in fun: rep.append('%s\tfunctions in one language' % i); continue
        c['attrs'].append([func_desc.NAME[0], func_desc.NAME[1], fun['2'][1], fun['3'][1]])
    C[i] = c
bad = func_desc.finish(C, A); rep += ['%s\tfunctions not paired' % i for i in bad]
for i in bad: C.pop(i, None)
st['func cards'] = sum(any(x == list(func_desc.NAME) for x in c['del']) for c in C.values())
json.dump(C, open(O + '/content.json', 'w'), ensure_ascii=False, indent=0); open(O + '/report.tsv', 'w').write('\n'.join(rep) + ('\n' if rep else ''))
print(len(C), 'cards', st, 'report', len(rep))
