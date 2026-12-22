#!/usr/bin/env python3
"""virok_parse.py <work dir> <out dir>: supplier pages <work dir>/virok/<code>_<ua|ru>.html (fetch_virok.py) -> <out dir>/virok.json:
code -> {ua|ru: {url, name, info: [[name, value]], text: [lines]}}. "Опис" block and the table "Додаткова інформація" only; page text is data."""
import html, json, os, re, sys
W, O = sys.argv[1:3]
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
