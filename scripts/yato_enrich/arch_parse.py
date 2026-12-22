#!/usr/bin/env python3
"""arch_parse.py <work dir> <out dir>: archived yato.com product pages (<work dir>/arch/<code>.html, fetch_arch.py; Polish first) ->
<out dir>/toya.json in the format of parse.py (code -> {url, title, crumbs, rows, text, img}), so attrs.py and the rest of the TOYA chain read it.
Table "Dane techniczne": "Name [unit]" / "Name (unit)" -> [Name, "value unit"]; gross weight, cartons and pallets are not product facts and go;
"Net weight" -> Masa; the block "Zawartość opakowania" -> row "Zawartość zestawu" (the kit, put in the text later by kit_purpose)."""
import html, json, os, re, sys
W, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True)
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
DROP = re.compile(r'(?i)^(EAN|Mar[ck]a|Марк[аи]?|Brand|Jednostka|Unit|Master Carton.*|Inner Box.*|Color Box.*|Opakowanie|Упаковка|Pal|Waga brutto.*|weight \(kg\)|Gross weight.*|Numer indeksu|Simbol|Symbol|Tworzywo)$')
# names of the old site -> the names of toya24 that param_map.tsv knows
ALIAS = {'Waga': 'Masa', 'Ilość elementów': 'Liczba sztuk w zestawie', 'Ilość': 'Liczba sztuk w zestawie', 'Zestaw': 'Liczba sztuk w zestawie',
         'Zapięcie': 'Rodzaj zapięcia', 'Obroty min/max': 'Obroty', 'Ciśnienie maksymalne': 'Ciśnienie', 'Ilość ramion': 'Liczba ramion',
         'Prędkość obrotowa': 'Obroty', 'Weight': 'Masa', 'Material': 'Materiał'}
UNIT = {'cm3': 'cm³', 'KM': 'KM', 'cal/cm': ''}
def row(n, v):
    n, v = txt(n), re.sub(r'g/mkw\b', 'g/m²', txt(v).replace('\u2013', '-'))
    if not v or DROP.match(n): return None
    if re.match(r'(?i)net weight|waga netto', n): n, v = 'Masa', v + ' kg' if re.fullmatch(r'[\d.,]+', v) else v
    m = re.fullmatch(r'(.+?)\s*[\[(]([^\])]+)[\])]', n)
    if m and m.group(2) not in ('cal/cm',) and ALIAS.get(m.group(1)): n = ALIAS[m.group(1)] + ' [' + m.group(2) + ']'; m = re.fullmatch(r'(.+?)\s*[\[(]([^\])]+)[\])]', n)
    n0 = ALIAS.get(n, n); n = n0
    if m and m.group(2) not in ('cal/cm',):
        u = UNIT.get(m.group(2), m.group(2)); n = m.group(1)
        if re.fullmatch(r'[\d.,\s~x/()"±<>+\-]+', v): v = v + ' ' + u
    return [n, re.sub(r'g/mkw\b', 'g/m²', v)]
def one(f):
    h = open(f, encoding='utf-8', errors='replace').read(); u = (re.search(r'<!-- URL (\S+)', h) or [None, ''])[1]
    h = re.sub(r'(?s)<(script|style|svg)\b.*?</\1>', '', h); rows = []
    for n, v in re.findall(r'(?s)<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>', h):
        r = row(n, v)
        if r and r not in rows: rows.append(r)
    sec = {}
    for m in re.finditer(r'(?s)<h2[^>]*>(.*?)</h2>(.*?)(?=<h2|<div class="w3-container w3-padding-medium)', h): sec[txt(m.group(1))] = m.group(2)
    desc = next((v for k, v in sec.items() if re.match(r'(?i)opis produktu|product description|descrierea', k)), '')
    kit = next((v for k, v in sec.items() if re.match(r'(?i)zawarto|package content|con.inutul', k)), '')
    lines = []
    for x in re.split(r'(?i)<br\s*/?>|</?p>|\n', desc):
        x = txt(x)
        if x and x not in lines: lines.append(x)
    k = [txt(x).strip(' -') for x in re.split(r'(?i)<br\s*/?>|\n', kit)]; k = [x for x in k if x and not x.endswith(':')]   # "W opakowaniu fabrycznym powinny się znajdować:" is a heading
    if k: rows.append(['Zawartość zestawu', '; '.join(k)])
    img = sorted(set(re.findall(r'https?://(?:www\.)?yato-shop\.pl/media/catalog/product/[^"\'\s]+?\.jpe?g', h)) | set(re.findall(r'https?://(?:www\.)?yato\.com/[^"\'\s]*?/products?/[^"\'\s]+?\.jpe?g', h)))
    t = re.search(r'(?s)<title>(.*?)</title>', h)
    ti = re.sub(r'\s*-\s*Yato\s*$', '', txt(t.group(1))) if t else ''
    lang = (re.search(r'/products/(\d+)/', u) or [None, ''])[1]   # 4 Polish, 5 English, 12 Russian
    return dict(url=u, lang=lang, title=ti, crumbs=['yato.com', 'products', ti], rows=rows, text=lines, img=img)  # no crumbs there: series.py groups by the title
R = {}
for f in sorted(os.listdir(W + '/arch')):
    if f.endswith('.html'): R[f[:-5]] = one(W + '/arch/' + f)
json.dump(R, open(O + '/toya.json', 'w'), ensure_ascii=False, indent=0)
print(len(R), 'pages; rows', sum(len(r['rows']) for r in R.values()), 'without rows', sum(not r['rows'] for r in R.values()), 'without text', sum(not r['text'] for r in R.values()), 'with images', sum(bool(r['img']) for r in R.values()))
