#!/usr/bin/env python3
"""maker_facts.py <work dir>: maker facts of every catalogue product -> maker.json: article -> {id, name, cats, attrs, points (Polish text of the page), images, sheets: {uk|ru|en: [{file, title, text, points, eans, tech}]}}"""
import collections, glob, html, json, os, sys, re
W = sys.argv[1]; os.chdir(W + '/maker')
C = {}
for f in glob.glob('api/p*.json'):
    for p in json.load(open(f)):
        C[p['id']] = p
name = lambda u: 'txt/' + re.sub(r'[^\w.-]', '_', '_'.join(u.split('/')[-3:]))[:-4] + '.txt'
ws = lambda s: re.sub(r'\s+', ' ', s.replace('\u200b', '').replace('\xa0', ' ').replace('\u2013', '-').replace('\u2014', '-')).strip()
A = r'(?:Опис продукту|Описание продукта|[OО]писание|Product(?:\u2019s|.s)? description|Description|Opis produktu)'
B = r'(?:Властивості|[XХ]арактеристик[аи]|Charakteristics?|Characteristics?|Charakteristika|Charakterystyka)'
T = r'(?:Технічні дані|[TТ]ехническ\w+ (?:характеристик\w+|параметры|данные)|Technical (?:data|specifications?)|Dane techniczne)'
H = lambda r: re.compile(r'(?mi)^[ \t]*' + r + r'[ \t]*:?[ \t]*$')
def points(s):
    out = []
    for l in s.split('\n'):
        l = l.rstrip()
        if not l.strip() or re.match(r'^\s*[,;.]\s*$', l): continue
        m = re.match(r'^\s*(?:[\u25a0\u2022\u25aa\u25cf\uf0a7\u00b7*]|\.{1,2}(?=\s))\s*,?\s*(.*)$', l); d = re.match(r'^\s*[-\u2013\u2014\uf02d]\s*(.*)$', l)
        if m: out.append(ws(m[1]))
        elif d: out.append('- ' + ws(d[1]))
        elif out: out[-1] = ws(out[-1] + ' ' + l)
        else: out.append(ws(l))
    return [x for x in out if x.strip(' ,;.-')]
def sheet(f):
    t = open(f, encoding='utf-8').read(); t = re.split(r'H\u00f6gert Technik GmbH', t)[0]; a, b, c = (H(x).search(t) for x in (A, B, T))
    e = c.start() if c else len(t); r = dict(file=os.path.basename(f), title=ws(re.sub(r'(?i)КАРТА ПРОДУКТУ|ОБЩАЯ ИНФОРМАЦИЯ О ПРОДУКТЕ|PRODUCT (?:CARD|DATA ?SHEET|INFORMATION|SHEET)|КАРТА ПРОДУКТА|КАРТОЧКА ПРОДУКТА|KARTA PRODUKTU', '', t[:(a or b or c).start() if (a or b or c) else 200])))
    r['text'] = ws(t[a.end():b.start() if b and b.start() > a.end() else e]) if a else ''; r['points'] = points(t[b.end():e]) if b and b.end() <= e else []
    r['tech'] = [re.sub(r'\s{2,}', ' | ', l.strip()) for l in t[e:].split('\n')[1:] if l.strip()] if c else []; r['eans'] = sorted(set(re.findall(r'\b\d{13}\b', t))); return r
def page(d):
    s = html.unescape(html.unescape(d)); s = re.sub(r'(?i)</?(?:p|li|br|div|h\d|ul)\b[^>]*>', '\n', s); s = re.sub(r'<[^>]+>', '', s); s = re.sub(r'\[/?[a-z_]+(?:\s[^\]]*=[^\]]*)?\]', '\n', s)
    m = re.search(r'(?s)Co wyr\u00f3\u017cnia ten produkt(.*?)(?:Szczeg\u00f3lnie wykorzystywany|Gwarancja\s*\n|Dane techniczne|Produkty podobne|$)', s); return [x for x in (ws(l) for l in (m[1] if m else '').split('\n')) if x.strip(' ,;.-')]
O = {}; st = collections.Counter()
for i, p in C.items():
    r = dict(id=i, name=ws(html.unescape(p['name'])), url=p['permalink'], cats=[html.unescape(c['name']) for c in p['categories']], images=[x['src'] for x in p['images']], points=page(p['description']),
             attrs=[[ws(html.unescape(a['name'])), [ws(html.unescape(t['name'])) for t in a['terms']]] for a in p['attributes'] if a['name'] != 'Producent'], sheets={'uk': [], 'ru': [], 'en': []})
    for u in sorted(set(re.findall(r'https?://[^\s\]<&]+?\.pdf', html.unescape(p['description'])))):
        m = re.search(r'_(UA|UK|RU|EN)(?:[-_]\d+)*\.pdf$', u, re.I)
        if m and os.path.exists(name(u)): r['sheets'][{'UA': 'uk', 'UK': 'uk', 'RU': 'ru', 'EN': 'en'}[m[1].upper()]].append(sheet(name(u)))
    O[p['sku'].upper()] = r; st['products'] += 1; st['polish points'] += bool(r['points'])
    for l in r['sheets']: st[l + ' sheet'] += bool(r['sheets'][l]); st[l + ' points'] += any(x['points'] for x in r['sheets'][l]); st[l + ' ean'] += any(x['eans'] for x in r['sheets'][l])
    st['nothing but the name'] += not r['points'] and not r['attrs'] and not any(x['points'] for v in r['sheets'].values() for x in v)
json.dump(O, open('maker.json', 'w'), ensure_ascii=False); print(dict(st))
