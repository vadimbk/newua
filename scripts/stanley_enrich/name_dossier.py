"""Compact dossier for cards with a doubtful name: our name and attributes against the maker pages.

Usage: name_dossier.py <work> > <work>/fixnames/dossier.txt
"""
import json, re, sys
W = sys.argv[1]
load = lambda f: json.load(open(f'{W}/{f}'))
cards, pages, content, hits, deal, roz = map(load, ['before_ls_dump.json', 'pages.json', 'content.json', 'hit_all.json', 'dealers.json', 'rozetka.json'])
ids = []
for m in re.finditer(r'(?<!\d)(\d{6})(?:-(\d{6}))?(?!\d)', re.sub(r'checked 2026-12-22', '', open(f'{W}/reports.md').read())):
    a, b = m.group(1), m.group(2)
    for i in range(int(a), int(b or a) + 1):
        if str(i) in cards and str(i) not in ids:
            ids.append(str(i))
clean = lambda s: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s or '')).strip()
def numbered(text, lim):
    out = [s for s in re.split(r'(?<=[.;!])\s+', clean(text)) if re.search(r'\d', s)]
    return ' | '.join(out)[:lim]
for p in ids:
    c = cards[p]
    print(f"\n#{p} {c['mpn']} q{c['quantity']} :: {c['name']['2']}")
    print('  a:', '; '.join(f'{x[0]}={x[2]}' for x in content[p]['attrs'] if re.search(r'\d', x[2]) or x[0] in ('Тип', 'Материал', 'Комплектация'))[:330])
    seen = set()
    for cc, u in hits.get(p, {}).items():
        art = u.split('/')[-2]
        g = pages.get(f'{cc}_{art}') or pages.get(f'{cc}_{art.upper()}')
        if g and cc in ('ua', 'uk', 'en', 'fr', 'pl'):
            t = clean(g['name'])
            n = numbered(g['desc'], 130) if cc in ('ua', 'uk', 'en') else ''
            pr = '; '.join(v for k, v in g['props'] if re.search(r'Довжина|Length', k) and re.search(r'\d', v))
            print(f'  {cc}: {t} | {n} | {pr[:60]}')
    if not hits.get(p):
        for r in (roz.get(p) or [])[:2]:
            print('  roz:', r['title'][:140])
        for r in (deal.get(p) or [])[:2]:
            print('  shop:', r['name'][:140])
