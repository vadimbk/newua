#!/usr/bin/env python3
"""shop_facts.py <work dir>: shop.hoegert.com products.json pages -> shop.json (sku -> title, url, text lines, images, option) and the photos of cards that have no page on hoegert.com -> hoegert/img/shop_*"""
import collections, glob, html, json, os, re, sys, requests
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; os.chdir(W); ws = lambda s: re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip(); S = {}
for f in sorted(glob.glob('shop/p*.json')):
    for p in json.load(open(f))['products']:
        t = re.sub(r'(?i)</?(?:p|li|br|div|h\d|ul|tr)\b[^>]*>', '\n', p['body_html'] or ''); t = [x for x in (ws(html.unescape(re.sub('<[^>]+>', ' ', l))) for l in t.split('\n')) if x]
        for v in p['variants']:
            if v.get('sku'): S[v['sku'].upper().strip()] = dict(title=ws(p['title']), variant=v['title'], url='https://shop.hoegert.com/products/' + p['handle'], tags=p['tags'], text=t, images=[re.sub(r'\?.*', '', i['src']) for i in p['images']])
json.dump(S, open('shop.json', 'w'), ensure_ascii=False)
M = json.load(open('maker/match.json')); D = json.load(open('dump_ls_1.json')); base = lambda a: re.sub(r'^\.|[_.]\d*$', '', a); st = collections.Counter(); L = {}; left = []
for p, m in M.items():
    if m['how'] == 'set': st['set', bool(m['eopt'])] += 1; continue
    s = S.get(m['art']) or S.get(base(m['art'])); w = 'maker' if m['maker'] else 'shop only' if s else 'none'
    if w == 'none' and re.match(r'HT5K\d+', m['art']):
        k = re.match(r'(HT5K\d+(?:-\d(?=-))?)', m['art'])[1]; c = [x for x in S if re.match(re.escape(k) + r'-(?!\d-)', x)]
        if c: w = 'shop sibling'; s = S[c[0]]
    st[w, bool(m['eopt'])] += 1
    if w in ('shop only', 'shop sibling'):
        for i in s['images']: L[i] = 'maker/img/shop_' + re.sub(r'[^\w.-]', '_', i.rsplit('/', 1)[1])
    if w == 'none': left.append((m['art'], p, bool(m['eopt']), D[p]['quantity'], len(html.unescape(D[p]['desc'].get('2', ''))), len(D[p]['attrs']), html.unescape(D[p]['name'].get('2', ''))[:70]))
print({str(k): v for k, v in st.items()}); print(len(L), 'shop photos')
def get(x):
    if os.path.exists(x[1]): return 'kept'
    r = requests.get(x[0], timeout=60, headers={'User-Agent': 'Mozilla/5.0'})
    if r.status_code == 200: open(x[1], 'wb').write(r.content)
    return r.status_code
with ThreadPoolExecutor(6) as ex: print(collections.Counter(ex.map(get, L.items())))
json.dump(left, open('no_maker.json', 'w'), ensure_ascii=False); g = [x for x in left if not x[2]]
print(len(left), 'without a maker source,', len(g), 'of them not on eopt either,', sum(x[3] != '0' for x in g), 'of those in stock'); print(collections.Counter(x[0][:4] for x in left)); print(*left[::14], sep='\n')
