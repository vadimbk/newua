#!/usr/bin/env python3
"""parse_gi.py <match.json> <pages dir> <out.json>
Facts of grandinstrument.ua pages (fetch_gi.py) per card: per language name, article, brand, breadcrumbs, characteristics
(full list when the AJAX answer exists), kit rows (name with code, quantity), description HTML, full-size gallery photos.
Cards whose page is missing or whose article on the page differs from our code are reported with a reason."""
import gzip, html, json, os, re, sys

match, pages, outp = sys.argv[1:4]


def rd(p):
    if not os.path.exists(p):
        return None
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        return f.read()


def txt(s):
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xa0', ' ')
    return '\n'.join(re.sub(r'[ \t]+', ' ', l).strip() for l in s.split('\n') if l.strip())


def rows(block, vcls):
    out = []
    for m in re.finditer(r'class="col-12 col-md-\d property-name"[^>]*>(.*?)</div>\s*<div class="col-12 col-md-\d property-value[^"]*"[^>]*>(.*?)</div>', block, re.S):
        out.append([txt(m.group(1)), [v for v in txt(m.group(2)).split('\n') if v]])
    return out


def ajax_block(p):
    s = rd(p)
    if s is None:
        return None
    d = json.loads(s)
    return d.get('.chars-table-wrapper') or d.get('.sets-table-wrapper') or list(d.values())[-1]


def section(h, cls):
    i = h.find('class="%s"' % cls)
    if i < 0:
        return ''
    j = h.find('btn-showmore', i)
    k = h.find('</div>\n                                            </div>', i)
    end = min(x for x in (j, k, i + 200000) if x > 0)
    return h[i:end]


def parse(h, base):
    f = {}
    m = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    f['h1'] = txt(m.group(1)) if m else ''
    m = re.search(r'Артикул:</b>\s*<span class="vendor-code">([^<]*)<', h) or re.search(r'"sku"\s+content="([^"]*)"', h)
    f['article'] = html.unescape(m.group(1)).strip() if m else ''
    m = re.search(r'href="https://grandinstrument\.ua/(?:ua/)?vendors/([^/"]+)/?"[^>]*>\s*([^<]+?)\s*<', h)
    f['vendor'] = [m.group(1), html.unescape(m.group(2))] if m else None
    f['crumbs'] = [txt(x) for x in re.findall(r'<li class="breadcrumb-item[^"]*"[^>]*>(.*?)</li>', h, re.S)]
    cb = ajax_block(base + '.chars.json.gz')
    f['chars'] = rows(cb if cb else section(h, 'chars-table-wrapper'), 'property-value')
    f['chars_full'] = bool(cb) or 'chars-show' not in h
    sb = ajax_block(base + '.sets.json.gz')
    sets = rows(sb if sb else section(h, 'sets-table-wrapper'), 'property-value')
    f['kit'] = [[n, (q[0] if q else '')] for n, q in sets]
    f['kit_full'] = bool(sb) or 'sets-show' not in h
    m = re.search(r'itemprop="description">(.*?)</div>\s*</div>', h, re.S)
    f['desc'] = m.group(1).strip() if m else ''
    gal = re.search(r'gallery-main(.*?)gallery-thumbs', h, re.S)
    f['photos'] = list(dict.fromkeys(re.findall(r'<a href="(https://grandinstrument\.ua/storage/app/uploads/[^"]+)"', gal.group(1)))) if gal else []
    f['videos'] = re.findall(r'(?:youtube\.com/embed/|youtu\.be/)([\w-]{6,})', h)
    return f


def norm(a):
    return re.sub(r'[^a-z0-9а-яіїєґ]', '', a.lower())


M = json.load(open(match))
res, prob = {}, {}
for pid, v in M['hit'].items():
    slug = v['slugs'][0]
    r = {'code': v['code'], 'slug': slug}
    for lang in ('uk', 'ru'):
        base = os.path.join(pages, '%s_%s' % (lang, slug))
        h = rd(base + '.html.gz')
        if h is None:
            prob.setdefault(pid, []).append(lang + ' not fetched'); continue
        if h.startswith('<!-- HTTP'):
            prob.setdefault(pid, []).append(lang + ' ' + h[5:60]); continue
        r[lang] = parse(h, base)
    if 'uk' in r and norm(r['uk']['article']) != norm(v['code']):
        prob.setdefault(pid, []).append('article on page %r != %r' % (r['uk']['article'], v['code']))
    res[pid] = r
json.dump({'cards': res, 'problems': prob}, open(outp, 'w'), ensure_ascii=False)
print('cards', len(res), 'problems', len(prob))
