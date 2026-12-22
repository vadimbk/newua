#!/usr/bin/env python3
"""arch_todo.py <work dir>: archive_todo.tsv (key, article, timestamp, url) for every article that lacks a live RU or UK page:
the newest snapshot per language group (RU: ru_ru, kz_ru, by_ru, diy ru_ru; UK: ua_uk, diy ua_uk; OTHER: pl, gb, de) when no live page
of that group exists; OTHER only when neither RU nor UK is there. key = <group>_<article> is the file name in arch/."""
import json, os, sys
W = sys.argv[1]; m = json.load(open(W + '/cdx_match.json'))
G = {'RU': ('ru_ru', 'kz_ru', 'by_ru', 'www_bosch-diy_com_ru_ru_'), 'UK': ('ua_uk', 'www_bosch-diy_com_ua_uk_'),
     'OT': ('www_bosch-professional_com_pl_pl_products_', 'www_bosch-professional_com_gb_en_products_', 'www_bosch-professional_com_de_de_products_',
            'www_bosch-diy_com_pl_pl_', 'www_bosch-diy_com_de_de_')}
live = lambda loc, a: os.path.exists('%s/live/%s/%s.html' % (W, loc, a))
out = open(W + '/archive_todo.tsv', 'w'); n = 0
for a, rows in m.items():
    art = next(l.split('\t')[1] for l in open(W + '/bosch_ids.tsv') if l.split('\t')[1].upper() == a)
    has = {'RU': live('kz_ru', art), 'UK': live('ua_uk', art)}
    has['OT'] = has['RU'] or has['UK'] or any(live(x, art) for x in ('pl_pl', 'de_de', 'gb_en', 'br_pt'))
    got = set()
    for g, srcs in G.items():
        if has[g]: continue
        if g == 'OT' and got: continue
        c = [r for r in rows if r[0] in srcs and '?' not in r[2]]
        if not c: continue
        r = max(c, key=lambda r: (srcs.index(r[0]) == 0, r[1]))
        got.add(g); out.write('%s_%s\t%s\t%s\t%s\n' % (g, art, art, r[1], r[2])); n += 1
print(n, 'snapshots to fetch')
