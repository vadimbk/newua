#!/usr/bin/env python3
"""new_facts.py <work dir> <feed.xml> <feed.csv>: new VIROK cards (W/candidates.tsv of feed_check.py: code first) -> W/new_facts.json:
code -> {feed: {name, text, pics, category}, csv: {price, stock, purchase}, ru/ua: {name, sku, text, pics, maker} of virok.com.ua
(W/virok/<code>_<lang>.html, "\\" of a code is "~" in the file name), category_id by new_category.tsv}. Prints the coverage."""
import collections, csv, html, json, os, re, sys
import xml.etree.ElementTree as ET
W, FEED, CSV = sys.argv[1:4]; H = os.path.dirname(os.path.abspath(__file__)); un = lambda s: html.unescape(html.unescape(s or ''))
def md(h):
    h = re.sub(r'(?s)<(script|style|form|svg).*?</\1>|<!--.*?-->', '', h); h = re.sub(r'\s+', ' ', h)
    h = re.sub(r'</t[dh]>\s*', ' | ', h); h = re.sub(r'<li[^>]*>', '\n- ', h); h = re.sub(r'</(?:p|h\d|li|table|ul|ol|div|tr)>|<br\s*/?>', '\n', h)
    return re.sub(r'\n\s*(?:\n\s*)*', '\n', re.sub(r'[ \t\xa0]+', ' ', un(re.sub(r'<[^>]+>', '', h)))).strip()
def page(f):
    s = open(f, encoding='utf-8', errors='replace').read(); n = re.search(r'(?s)<h1[^>]*>(.*?)</h1>', s); sku = re.search(r'(?s)class="sku-label">[^<]*</span>\s*([^<]*?)\s*<', s)
    m = re.search(r'(?s)<div class="std">(.*?)</div>', s[n.start():] if n else s)
    mk = re.search(r'(?s)<th class="label">(?:Производители|Виробники)</th>\s*<td class="data">(.*?)</td>', s)
    pics = list(dict.fromkeys(re.sub(r'/cache/\d+/[^/]+/(?:\d+x\d*/)?[0-9a-f]{32}', '', u) for u in re.findall(r'https://virok\.com\.ua/media/catalog/product/cache/\d+/image/[^"\' ]+', s)))
    u = re.search(r'<!-- URL (\S+) -->', s)
    return dict(name=md(n[1]) if n else '', sku=sku[1].strip() if sku else '', text=md(m[1]) if m else '', pics=pics, maker=md(mk[1]) if mk else '', url=u[1] if u else '')
RULES = [(re.compile(l.split('\t')[0]), int(l.split('\t')[1])) for l in open(H + '/new_category.tsv', encoding='utf-8') if l.strip() and not l.startswith('#')]
root = ET.parse(FEED).getroot(); CN = {c.get('id'): (c.text or '', c.get('parentId')) for c in root.iter('category')}
def cpath(i):
    p = []
    while i in CN: p.append(CN[i][0]); i = CN[i][1]
    return ' / '.join(reversed(p))
FD = {}
for o in root.iter('offer'):
    v = (o.findtext('vendorCode') or '').strip()
    if v and v not in FD: FD[v] = dict(name=un(o.findtext('name')).strip(), text=md(re.sub(r'\n', '<br>', o.findtext('description') or '')), pics=[p.text.strip() for p in o.findall('picture')],
                                       brand=''.join(p.text or '' for p in o.findall('param') if p.get('name') == 'BRAND'), category=cpath(o.findtext('categoryId')), qty=o.findtext('quantity'), price=o.findtext('price'))
CS = {r['sku']: dict(price=float(r['price']), stock=int(r['stock']), purchase=float(r['purchase'])) for r in csv.DictReader(open(CSV, encoding='utf-8'), delimiter=';')}
O = {}; st = collections.Counter()
for l in open(W + '/candidates.tsv', encoding='utf-8'):
    k = l.split('\t')[0].strip()
    if not k or k == 'code': continue
    f = FD[k]; o = dict(code=k, feed=f, csv=CS.get(k)); st['cards'] += 1; st['in csv'] += k in CS
    o['category_id'] = next((c for r, c in RULES if r.search(f['name'])), 0); st['no category'] += not o['category_id']
    for lg in ('ru', 'ua'):
        p = '%s/virok/%s_%s.html' % (W, k.replace('\\', '~'), lg)
        if os.path.exists(p):
            o[lg] = page(p); st[lg + ' pages'] += 1; st[lg + ' text'] += len(o[lg]['text']) > 40; st[lg + ' pics'] += len(o[lg]['pics'])
            if o[lg]['sku'].upper() != k.upper(): print('SKU', k, lg, o[lg]['sku'])
    st['feed text'] += len(f['text']) > 40; st['feed pics'] += len(f['pics']); O[k] = o
json.dump(O, open(W + '/new_facts.json', 'w'), ensure_ascii=False, indent=0); print(dict(st))
for k, o in O.items():
    if not o['category_id']: print('NO CATEGORY', k, o['feed']['name'])
