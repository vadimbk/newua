#!/usr/bin/env python3
"""parse.py <work dir>: live/<site>_<article>.html.gz -> pages.json {"<site>_<article>": {name, desc, props [[name, value]], ean, images, bullets, includes, crumbs}}.
Everything comes from the JSON-LD blocks of the page; the feature list and "Includes" from the visible part. Read only."""
import glob, gzip, html, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
W = sys.argv[1]
FEAT = 'Особливості|Характеристики та переваги|Features|Cechy|Funkcje|Caractéristiques|Fonctionnalités'
SPEC = 'Технічні характеристики|Specifications|Specyfikacje|Specyfikacja|Dane techniczne|Spécifications|Caractéristiques techniques'
INC = 'Включає|Includes|Zawiera|W zestawie|Comprend|Inclus|Contient'
END = 'Гарантія|Warranty|Gwarancja|Garantie|Послуги|Services|Usługi|Serwis|Підтримка клієнтів|Customer Support'
def one(f):
    t = gzip.open(f, 'rt', encoding='utf-8').read(); o = {'name': '', 'desc': '', 'props': [], 'ean': '', 'images': [], 'bullets': [], 'includes': [], 'crumbs': []}
    k = os.path.basename(f)[:-8]; art = k.split('_', 1)[1]
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S):
        try: j = json.loads(m[1])
        except Exception: continue
        if j.get('@type') == 'BreadcrumbList': o['crumbs'] = [e['item'].get('name', '') for e in j['itemListElement']][1:-1]
        if j.get('@type') == 'Product':
            o['name'] = html.unescape(j.get('name') or ''); o['desc'] = html.unescape(j.get('description') or ''); o['sku'] = j.get('sku', '')
            o['img0'] = re.sub(r'(_\d+)?(_\d{3,4})?\.\w+$', '', (j['image'][0] if isinstance(j.get('image'), list) and j['image'] else j.get('image') or '').rsplit('/', 1)[-1])
            o['props'] = [[p['name'].strip(), str(p['value']).strip()] for p in j.get('additionalProperty') or [] if p.get('value') not in (None, '')]
    im = {}
    for m in re.finditer(r'https?:(?:\\u002F|/|\\/){2}assets\.[^"\s\\)]+?(?:(?:\\u002F|\\/)[^"\s\\)]+?)*?\.(?:jpg|jpeg|png|webp)', t):
        u = re.sub(r'\\u002F|\\/', '/', m[0]); b = u.rsplit('/', 1)[1]
        if any(q and re.match(re.escape(q.lower()) + r'[_.]', b.lower()) for q in (art, o.get('img0'))):   # files are named without -XJ/-QZ or the leading 0- on some pages
            s = re.sub(r'(_(?:320|480|640|768|1024|1280|1680|1920|2560))?\.\w+$', '', b); w = re.search(r'_(\d{3,4})\.\w+$', b)
            if s not in im or (int(w[1]) if w else 9999) > im[s][0]: im[s] = ((int(w[1]) if w else 9999), u)
    o['images'] = [im[s][1] for s in sorted(im)]
    b = re.sub(r'<(script|style|svg)\b.*?</\1>', ' ', t, flags=re.S); b = html.unescape(re.sub(r'\s*(?:<[^>]+>\s*)+', '\n', b)); L = [x.strip() for x in b.split('\n') if x.strip()]
    def sec(a, z):
        for i, x in enumerate(L):
            if re.fullmatch(a, x):
                r = []
                for y in L[i + 1:]:
                    if re.fullmatch(z, y): return r
                    r.append(y)
                    if len(r) > 60: break
        return []
    o['bullets'] = sec(FEAT, SPEC + '|' + INC + '|' + END); o['includes'] = sec(INC, END)
    e = [v for n, v in o['props'] if re.search(r'Штрих|Barcode|kreskowy|barres|UPC', n, re.I)]; o['ean'] = e[0] if e else ''
    return k, o
if __name__ == '__main__':
    R = json.load(open(W + '/pages.json')) if os.path.exists(W + '/pages.json') and '--all' not in sys.argv else {}   # restartable: only new files are parsed
    with ProcessPoolExecutor(2) as p: R.update(p.map(one, [f for f in sorted(glob.glob(W + '/live/*.html.gz')) if os.path.basename(f)[:-8] not in R], chunksize=20))
    json.dump(R, open(W + '/pages.json', 'w'), ensure_ascii=False)
    import collections as C
    print(len(R), 'no name', sum(not v['name'] for v in R.values()), 'no props', sum(not v['props'] for v in R.values()), 'no img', sum(not v['images'] for v in R.values()), 'no bullets', sum(not v['bullets'] for v in R.values()), 'no inc', sum(not v['includes'] for v in R.values()), 'no ean', sum(not v['ean'] for v in R.values()))
    for s in ('ua', 'uk', 'pl', 'fr', 'us'):
        c = C.Counter(n for k, v in R.items() if k.startswith(s) for n, _ in v['props']); print(s, len(c), c.most_common(70 if s == 'ua' else 12))
