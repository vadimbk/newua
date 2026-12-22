#!/usr/bin/env python3
"""parse_old.py <html file> [article]: facts of an archived bosch-professional.com product page of the old layout (2018-2022: O09a
technical data, O16a variations, M49 highlights) in the same JSON form as parse_live.py. Pages of the new layout go to parse_live.
Images: variant image of the article (O16a) and the technical data image (O09a), as live Bosch media URLs of size 1434x828."""
import re, html, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_live import parse as parse_new, txt

MED = r'(?:https?://[^"\s]*?)?/binary/ocsmedia/optimized/\d+x\d+/(o\d+v\d+_[^"\s]+?\.(?:png|jpg))'
big = lambda f: 'https://www.bosch-professional.com/binary/ocsmedia/optimized/1434x828/' + f

def section(s, mod):
    i = s.find('data-track_moduletype="%s"' % mod)
    return s[i: s.find('</section>', i)] if i > 0 else ''

def parse_oldest(s, art):
    """site of 2011-2017: specs in section be-detail-technical-data, kit in the variant tile of the article (be-detail-product-executions),
    usage images on images.bosch-professional.com (mostly gone, kept as hints only). No EAN is taken from these pages."""
    o = {'title': '', 'category': [], 'gtin': '', 'images': [], 'bullets': [], 'summary': [], 'specs': [], 'kit': [], 'variant': '', 'layout': 'oldest'}
    h = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S); o['title'] = txt(h.group(1)) if h else ''
    i = s.find('id="be-detail-technical-data"'); seg = s[i: s.find('</section>', i)] if i > 0 else ''
    for n, v in re.findall(r'<tr>\s*<td>(.*?)</td>\s*<td class="sec">(.*?)</td>\s*</tr>', seg, re.S): o['specs'].append(['', txt(n).rstrip('*').strip(), txt(v)])
    i = s.find('id="be-detail-product-executions"'); seg = s[i: s.find('</section>', i)] if i > 0 else ''
    for m in re.finditer(r'<span class="prodno">(.*?)</span>\s*<ul class="content">(.*?)</ul>', seg, re.S):
        nr = re.sub(r'\D*$', '', txt(m.group(1)).split(':')[-1]).replace(' ', '')
        if nr.upper() == art.upper(): o['kit'] = [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', m.group(2), re.S) if txt(x)]; o['sku'] = art
    o['images_old'] = re.findall(r'href="(http://images\.bosch-professional\.com/[^"]+/productimages/usageimg/[^"]+)"', s)
    return o

def parse(s, art=None):
    if 'id="be-detail-technical-data"' in s: return parse_oldest(s, art)
    if 'O09b_technical_data_tools' in s or 'O16_b_product_variations' in s: return parse_new(s, art)
    o = {'title': '', 'category': [], 'gtin': '', 'images': [], 'bullets': [], 'summary': [], 'specs': [], 'kit': [], 'variant': '', 'layout': 'old'}
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try: j = json.loads(m.group(1))
        except Exception:
            g = re.search(r'"gtin13"\s*:\s*"(\d+)"', m.group(1)); n = re.search(r'"name"\s*:\s*"([^"]*)"', m.group(1)); k = re.search(r'"sku"\s*:\s*"([^"]*)"', m.group(1))
            if g and k: o['gtin'] = g.group(1); o['sku'] = k.group(1); o['title'] = n.group(1) if n else ''
            continue
        if isinstance(j, dict) and j.get('@type') == 'Product': o['title'] = j.get('name', ''); o['gtin'] = j.get('gtin13', '') or ''; o['sku'] = j.get('sku', '')
        if isinstance(j, dict) and j.get('@type') == 'BreadcrumbList': o['category'] = [e['item']['name'] for e in j.get('itemListElement', [])][:-1]
    seg = section(s, 'O09a_technical_data'); sec = ''; blocks = []
    for m in re.finditer(r'<th[^>]*>(.*?)</th>|<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*</tr>', seg, re.S):
        if m.group(1) is not None: blocks.append([txt(m.group(1)), []]); continue
        if not blocks: blocks.append(['', []])
        v = txt(m.group(3))
        blocks[-1][1].append([txt(m.group(2)).rstrip('*').strip(), v])
    keys = set()
    for sec, rows in blocks:
        mode = re.sub(r'^.*\((.*)\)\s*$', r'\1', sec); k = (mode, json.dumps(rows, ensure_ascii=False))
        if k in keys: continue
        keys.add(k); o['specs'] += [[sec, n, v] for n, v in rows]
    seg = section(s, 'M49_product_highlights')
    for h, body in re.findall(r'<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|$)', seg, re.S):
        lis = [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', body, re.S) if txt(x)]
        p = ' '.join(txt(x) for x in re.findall(r'<p[^>]*>(.*?)</p>', body, re.S) if txt(x))
        feats = [txt(x) for x in re.findall(r'data-content="([^"]*)"', body)]
        if lis or p: o['summary'].append([txt(h), p, lis])
        if feats: o['functions'] = feats
    imgs = []
    seg = section(s, 'O16a_product_variations')
    for m in re.finditer(r'<span class="a-ordernumber">(.*?)</span>', seg, re.S):
        nr = txt(m.group(1)).replace(' ', '')
        if art and nr.upper() != art.upper(): continue
        before = seg[:m.start()]; after = seg[m.end(): m.end() + 6000]
        hd = re.findall(r'<div class="headline hl3">(.*?)</div>', before[-3000:], re.S)
        if hd: o['variant'] = txt(hd[-1])
        ul = re.search(r'<ul class="m-conversion_area__ul">(.*?)</ul>', after, re.S)
        if ul: o['kit'] = [txt(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', ul.group(1), re.S) if txt(x)]
        im = re.findall(MED, before[-6000:])
        if im: imgs.append(im[-1])
        break
    tech = re.findall(MED, section(s, 'O09a_technical_data'))  # the picture next to the table is mostly a dimension drawing
    seen = []
    for f in imgs + tech:
        if f not in seen: seen.append(f)
    o['images'] = [big(f) for f in seen]; o['images_drawing'] = [big(f) for f in tech if f not in imgs]
    return o

if __name__ == '__main__':
    s = open(sys.argv[1], encoding='utf-8', errors='replace').read()
    print(json.dumps(parse(s, sys.argv[2] if len(sys.argv) > 2 else None), ensure_ascii=False, indent=1))
