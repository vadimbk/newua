#!/usr/bin/env python3
"""parse_toptul.py <pages dir (fetch_urls.py, index.tsv)> <out.json>
toptul.com product pages -> per page: title, category path, photos (full size), head lines (ITEM NO, series, finish, case size),
feature table rows (cell texts). Index code -> pages: a code counts when it is the first cell of a table row or follows "ITEM NO".
The tables are hand-made HTML and differ between pages: rows are kept as cell lists, their meaning is read later per group."""
import gzip, html, json, os, re, sys, collections

pages, outp = sys.argv[1:3]
CODE = re.compile(r'\b([A-Z]{2,5}[0-9][0-9A-Z]{2,10}(?:-[0-9A-Z]{1,6})?)\b')


def txt(s):
    s = re.sub(r'<br\s*/?>', '\n', s, flags=re.I)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xa0', ' ')
    return '\n'.join(re.sub(r'[ \t\r]+', ' ', l).strip() for l in s.split('\n') if l.strip())


def table_rows(h):
    out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', h, re.S | re.I):
        if re.search(r'<table', tr, re.I):
            continue
        cells = [txt(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S | re.I)]
        if any(cells):
            out.append(cells)
    return out


res, idx = {}, collections.defaultdict(set)
for line in open(os.path.join(pages, 'index.tsv'), encoding='utf-8'):
    f, url, code = line.rstrip('\n').split('\t')
    if code != '200' or f in res:
        continue
    with gzip.open(os.path.join(pages, f), 'rt', encoding='utf-8') as g:
        h = g.read()
    p = {'url': url}
    a = h.find('<h1'); b = h.find('id="inquiry-form"', a); b = h.find('wb-inquiry-btn-group', a) if b < 0 else b
    reg = h[a:b if b > a else len(h)]
    m = re.search(r'<h1[^>]*>(.*?)</h1>', reg, re.S)
    p['title'] = txt(m.group(1)) if m else ''
    m = re.search(r'category_path_link_box">(.*?)</div>', h, re.S)
    if m:
        p['cats'] = [txt(x) for x in re.findall(r'<a [^>]*>(.*?)</a>', m.group(1), re.S)][1:]
    else:
        m = re.search(r'<ol class="breadcrumb">(.*?)</ol>', h, re.S)
        p['cats'] = [txt(x) for x in re.findall(r'<a [^>]*>(.*?)</a>', m.group(1), re.S)][2:] if m else []
    ph = (re.findall(r'data-fancybox="single" data-src="([^"]+)"', h) + re.findall(r'product_photo_box[^>]*>\s*<figure><img src="([^"]+)"', h)
          + re.findall(r'data-fancybox="gallery" href="([^"]+)"', h) + re.findall(r'<a href="([^"]+)" class="wb-img-swapper"', h))
    ph = [re.sub(r'p_(\d+)_(\d+)', r'p-\1-\2', x) for x in ph]
    p['photos'] = list(dict.fromkeys(x if x.startswith('http') else 'https://www.toptul.com/' + x.lstrip('/') for x in ph))
    m = re.search(r'class="des-txt">(.*?)</div>\s*</div>\s*<div class="product-line">', reg, re.S) or re.search(r'product_description_box edit_box">(.*?)</div>\s*</div>', h, re.S)
    p['head'] = txt(m.group(1)).split('\n') if m else []
    rest = reg[m.end():] if m and m.start() < len(reg) and m.re.pattern.startswith('class="des-txt"') else reg
    p['features_text'] = txt(re.sub(r'<table.*</table>', ' ', rest, flags=re.S | re.I)).split('\n')[:60]
    p['rows'] = table_rows(reg)
    codes = set()
    for l in p['head']:
        mm = re.search(r'ITEM NO\.?\s*:?\s*(.+)', l, re.I)
        if mm:
            codes |= set(CODE.findall(mm.group(1)))
    for r in p['rows']:
        if r and r[0]:
            first = r[0].split('\n')[0]
            codes |= set(CODE.findall(first))
    p['codes'] = sorted(codes)
    res[f] = p
    for c in codes:
        idx[c].add(f)
json.dump({'pages': res, 'index': {k: sorted(v) for k, v in idx.items()}}, open(outp, 'w'), ensure_ascii=False)
print('pages', len(res), 'codes', len(idx), 'pages without code', sum(1 for p in res.values() if not p['codes']))
