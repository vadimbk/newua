#!/usr/bin/env python3
"""parse_diy.py <html file> [article]: facts of a bosch-diy.com product page (Next.js data) in the parse_live.py form:
specs (technicalSpecificationsSection), kit (scopeOfDeliverySection), bullets (productStageModel.benefits), summary (productDescriptionSection),
gtin and images (jsonLDModel, the offer of the article)."""
import re, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_live import txt

def models(s):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', s, re.S)
    if not m: return {}
    pg = json.loads(m.group(1))['props']['pageProps']['page']['page']; out = {}
    for v in pg.values():
        if isinstance(v, dict) and isinstance(v.get('models'), dict): out.update(v['models'])
    return out

def strings(o, key):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key and isinstance(v, str): yield v
            else: yield from strings(v, key)
    elif isinstance(o, list):
        for v in o: yield from strings(v, key)

def parse(s, art=None):
    M = models(s); o = {'title': '', 'category': [], 'gtin': '', 'images': [], 'bullets': [], 'summary': [], 'specs': [], 'kit': [], 'variant': '', 'layout': 'diy'}
    st = M.get('productStageModel') or {}
    o['title'] = st.get('name', ''); o['category'] = [st.get('category', '')] if st.get('category') else []
    o['bullets'] = [txt(b['name']) for b in st.get('benefits') or [] if b.get('name')]
    d = M.get('productDescriptionSection') or {}
    if d.get('text'): o['summary'].append([txt(d.get('headline', '')), txt(d['text'])])
    for p in (M.get('technicalSpecificationsSection') or {}).get('properties') or []:
        if p.get('name') and p.get('value'): o['specs'].append(['', txt(p['name']), txt(str(p['value']))])
    def kits(x):
        if isinstance(x, dict):
            if 'deliveryDetails' in x: yield x
            for v in x.values(): yield from kits(v)
        elif isinstance(x, list):
            for v in x: yield from kits(v)
    for k in kits(M.get('scopeOfDeliverySection') or {}):
        if art and str(k.get('orderNumber', '')).replace(' ', '').upper() != art.upper(): continue
        o['kit'] = [txt(x) for x in k.get('deliveryDetails') or [] if txt(x)]; o['gtin_variant'] = k.get('eanCode', ''); o['variant'] = k.get('name', '')
        break
    try: ld = json.loads(M.get('jsonLDModel') or '[]')
    except Exception: ld = []
    for x in ld if isinstance(ld, list) else [ld]:
        if not isinstance(x, dict): continue
        o['images'] = o['images'] or [re.sub(r'\?.*$', '', u) for u in x.get('image', [])]
        offers = x.get('offers') or []
        for of in offers if isinstance(offers, list) else [offers]:
            if isinstance(of, dict) and art and str(of.get('sku', '')).upper() == art.upper(): o['gtin'] = of.get('gtin13', '') or o['gtin']; o['sku'] = art
        if art and str(x.get('sku', '')).upper() == art.upper(): o['gtin'] = x.get('gtin13', '') or o['gtin']; o['sku'] = art
        o['gtin'] = o['gtin'] or ''
    if o.get('gtin_variant'): o['gtin'] = o['gtin_variant']
    return o

if __name__ == '__main__':
    s = open(sys.argv[1], encoding='utf-8', errors='replace').read()
    print(json.dumps(parse(s, sys.argv[2] if len(sys.argv) > 2 else None), ensure_ascii=False, indent=1))
