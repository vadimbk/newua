#!/usr/bin/env python3
"""virok_parse.py <work dir> <out dir>: supplier pages <work dir>/virok/<code>_<ua|ru>.html (fetch_virok.py) -> <out dir>/virok.json:
code -> {ua|ru: {url, name, info: [[name, value]], text: [lines]}}. "Опис" block and the table "Додаткова інформація" only; page text is data.
--maker: also adds to <out dir>/toya.json, for codes with no page there, the supplier's text as MAKER (UA, else RU; name first, lines of the
supplier's own address, dates, certificates and phones dropped) - for brands with no maker page anywhere (VOREL, STHOR, 2026-12-22)."""
import html, json, os, re, sys
W, O = sys.argv[1:3]; MK = '--maker' in sys.argv
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
R = {}
for f in sorted(os.listdir(W + '/virok')):
    m = re.fullmatch(r'(.+)_(ua|ru)\.html', f)
    if not m: continue
    h = open('%s/virok/%s' % (W, f), encoding='utf-8', errors='replace').read(); u = (re.search(r'<!-- URL (\S+)', h) or [None, ''])[1]
    h = re.sub(r'(?s)<(script|style)\b.*?</\1>', '', h)
    name = txt((re.search(r'(?s)<div class="product-name">\s*<h1[^>]*>(.*?)</h1>', h) or re.search(r'(?s)<h1[^>]*>(.*?)</h1>', h) or [None, ''])[1])
    info = [[txt(a), txt(b)] for a, b in re.findall(r'(?s)<th class="label">(.*?)</th>\s*<td class="data[^"]*">(.*?)</td>', h)]
    d = re.search(r'(?s)<div class="std">(.*?)</div>', h); lines = []
    for x in re.split(r'(?i)<br\s*/?>|</?p[^>]*>|</?li[^>]*>|</?div[^>]*>|\n', d.group(1) if d else ''):
        x = txt(x)
        if x and x not in lines: lines.append(x)
    R.setdefault(m.group(1), {})[m.group(2)] = dict(url=u, name=name, info=[r for r in info if r[0] not in ('Виробники', 'Производители')], text=lines)
json.dump(R, open(O + '/virok.json', 'w'), ensure_ascii=False, indent=0)
print(len(R), 'codes; with text', sum(any(v['text'] for v in r.values()) for r in R.values()), 'with info', sum(any(v['info'] for v in r.values()) for r in R.values()))

if MK:
    JUNK = re.compile(r'(?i)постачальник|поставщик|виробник:|производитель:|дата виготовлення|дата изготовления|термін придатності|срок годности|сертифікац|сертификац|вул\.|ул\.|\+38|\(03|тзов|тов |україна, м\.|^опис$|^описание$|^матеріал:$|^материал:$')
    F = O + '/toya.json'; T = json.load(open(F)) if os.path.exists(F) else {}; n = 0
    for c, r in R.items():
        if c in T and T[c]['text']: continue
        v = r.get('ua') if r.get('ua', {}).get('text') else r.get('ru') or r.get('ua')
        lines = [x for x in v['text'] if not JUNK.search(x) and x != v['name']]
        tx = [v['name'] + '. ' + ' '.join(lines)] if lines else []
        if c in T: T[c]['text'] = tx; n += bool(tx); continue   # catalogue rows without a text
        T[c] = dict(url=v['url'], lang='virok', title=v['name'], crumbs=['virok', 'virok', v['name']], rows=[], text=tx, img=[]); n += 1
    json.dump(T, open(F, 'w'), ensure_ascii=False, indent=0); print(n, 'supplier texts added as MAKER')
