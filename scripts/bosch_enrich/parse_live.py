#!/usr/bin/env python3
"""parse_live.py <html file> [article]: facts of one bosch-professional.com product page (live layout 2025+) as JSON on stdout:
title, category, gtin (variant tile data-gtin of the article, else JSON-LD gtin13), images (JSON-LD), bullets (stage), summary
paragraphs (headline -> text), specs [section, name, value] without repeated blocks, kit (variant tile of the article). Read only."""
import re, html, json, sys

def txt(x):
    x = re.sub(r'<br\s*/?>', ' ', x); x = re.sub(r'<[^>]+>', ' ', x)
    return re.sub(r'\s+', ' ', html.unescape(x)).replace('\u00a0', ' ').strip()

def parse(s, art=None):
    o = {'title': '', 'category': [], 'gtin': '', 'images': [], 'bullets': [], 'summary': [], 'specs': [], 'kit': [], 'variant': ''}
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try: j = json.loads(m.group(1))
        except Exception: continue
        if j.get('@type') == 'Product':
            o['title'] = j.get('name', ''); o['gtin'] = j.get('gtin13', '') or ''; o['images'] = j.get('image', []) or []
            o['sku'] = j.get('sku', '')
        if j.get('@type') == 'ProductGroup':  # family page: the variant of our article carries name, gtin, photos
            vs = [v for v in j.get('hasVariant', []) if art and str(v.get('sku', '')).upper() == art.upper()]
            o['group'] = j.get('name', '')
            if vs:
                v = vs[0]; o['title'] = v.get('name', ''); o['gtin'] = v.get('gtin13', '') or ''; o['images'] = v.get('image', []) or []; o['sku'] = v.get('sku', '')
        if j.get('@type') == 'BreadcrumbList':
            o['category'] = [e['item']['name'] for e in j.get('itemListElement', [])][:-1]
    st = re.search(r'<div class="o-gt-stage__info">(.*?)</div>', s, re.S)
    if st: o['bullets'] = [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', st.group(1), re.S) if txt(x)]
    i = s.find('M49a_product_highlights')
    if i > 0:
        seg = s[i:s.find('</section>', i)]
        for h, p in re.findall(r'<h3[^>]*>(.*?)</h3>\s*<p[^>]*>(.*?)</p>', seg, re.S): o['summary'].append([txt(h), txt(p)])
    i = s.find('O09b_technical_data_tools')
    if i > 0:
        seg = s[i:s.find('</section>', i)]; sec = ''; seen = set(); blocks = []
        for m in re.finditer(r'<h3[^>]*>(.*?)</h3>|<div class="table__body-row">\s*<div class="table__body-cell">(.*?)</div>\s*<div class="table__body-cell">(.*?)</div>', seg, re.S):
            if m.group(1) is not None: sec = txt(m.group(1)); blocks.append([sec, []]); continue
            if not blocks: blocks.append(['', []])
            blocks[-1][1].append([txt(m.group(2)).rstrip('*').strip(), txt(m.group(3))])
        # Bosch repeats vibration blocks: "Total vibration values (Mode)" and then "Mode" with the same rows - keep the first
        keys = set()
        for sec, rows in blocks:
            mode = re.sub(r'^.*\((.*)\)\s*$', r'\1', sec)
            k = (mode, json.dumps(rows, ensure_ascii=False))
            if k in keys: continue
            keys.add(k)
            for n, v in rows: o['specs'].append([sec, n, v])
    # variant tile of our article: data-gtin / data-sku on the dealer button, kit list after it
    for m in re.finditer(r'<p class="o-b-product_variations__partNr">.*?<span class=\'a-ordernumber\'>(.*?)</span>', s, re.S):
        nr = txt(m.group(1)).replace(' ', '')
        if art and nr.upper() != art.upper(): continue
        seg = s[m.end(): m.end() + 12000]; nxt = seg.find('o-b-product_variations__partNr'); seg = seg[:nxt] if nxt > 0 else seg
        g = re.search(r'data-gtin="(\d{8,14})"', seg)
        if g: o['gtin_variant'] = g.group(1)
        hd = re.search(r'<div class="o-b-product_variations__productHeadline">(.*?)</div>', s[max(0, m.start() - 1500): m.start()], re.S)
        if hd: o['variant'] = txt(hd.group(1))
        k = re.search(r'o-b-product_variations__additional">(.*?)</ul>', seg, re.S)
        if k: o['kit'] = [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', k.group(1), re.S) if txt(x)]
        break
    if o.get('gtin_variant'): o['gtin'] = o['gtin_variant']
    if not o['images']:  # family pages without a Product JSON-LD: the stage gallery
        i = s.find('O200_gt_stage'); seg = s[i: s.find('</section>', i)] if i > 0 else ''
        seen = []
        for u in re.findall(r'(https://www\.bosch-professional\.com/[a-z]{2}/[a-z]{2}/ocsmedia/\d+-\d+/(?:application|product|dimensional-drawing)-image/full/[^"\s,]+)', seg):
            mid = re.search(r'ocsmedia/(\d+-\d+)', u).group(1)
            if mid not in [re.search(r'ocsmedia/(\d+-\d+)', x).group(1) for x in seen]: seen.append(u)
        o['images'] = seen; o['images_from'] = 'stage'
    return o

if __name__ == '__main__':
    s = open(sys.argv[1], encoding='utf-8', errors='replace').read()
    print(json.dumps(parse(s, sys.argv[2] if len(sys.argv) > 2 else None), ensure_ascii=False, indent=1))
