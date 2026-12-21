#!/usr/bin/env python3
"""facts.py <work dir> <feed.xml>: all sources of a VIROK card -> facts.json: pid -> {code, name, name_uk, qty, old, old_uk, db, ru, ua (name, text, pics of
virok.com.ua), feed (name, text, pics of the supplier feed)}; prints the coverage."""
import collections, html, json, os, re, sys
import xml.etree.ElementTree as ET
W, FEED = sys.argv[1:3]; un = lambda s: html.unescape(html.unescape(s or ''))
def md(h):
    h = re.sub(r'(?s)<(script|style|form|svg).*?</\1>|<!--.*?-->', '', h); h = re.sub(r'\s+', ' ', h)
    h = re.sub(r'</t[dh]>\s*', ' | ', h); h = re.sub(r'<li[^>]*>', '\n- ', h); h = re.sub(r'</(?:p|h\d|li|table|ul|ol|div|tr)>|<br\s*/?>', '\n', h)
    return re.sub(r'\n\s*(?:\n\s*)*', '\n', re.sub(r'[ \t\xa0]+', ' ', un(re.sub(r'<[^>]+>', '', h)))).strip()
def page(f):
    s = open(f, encoding='utf-8', errors='replace').read(); n = re.search(r'(?s)<h1[^>]*>(.*?)</h1>', s); sku = re.search(r'(?s)class="sku-label">[^<]*</span>\s*([^<]*?)\s*<', s)
    m = re.search(r'(?s)<div class="std">(.*?)</div>\s*</div>', s[n.start():] if n else s)
    pics = list(dict.fromkeys(re.sub(r'/cache/\d+/[^/]+/(?:\d+x\d*/)?[0-9a-f]{32}', '', u) for u in re.findall(r'https://virok\.com\.ua/media/catalog/product/cache/\d+/image/[^"\' ]+', s)))
    return dict(name=md(n[1]) if n else '', sku=sku[1] if sku else '', text=md(m[1]) if m else '', pics=pics)
FD = {}
for o in ET.parse(FEED).getroot().iter('offer'):
    v = (o.findtext('vendorCode') or '').strip()
    if v: FD.setdefault(v, dict(name=un(o.findtext('name')).strip(), text=md(re.sub(r'\n', '<br>', o.findtext('description') or '')), pics=[p.text.strip() for p in o.findall('picture')], brand=''.join(p.text or '' for p in o.findall('param') if p.get('name') == 'BRAND')))
C = json.load(open(W + '/before_ls_dump.json')); F = {}; st = collections.Counter()
for p, c in C.items():
    k = re.sub(r'^1?V-', '', c['upc']); o = dict(code=k, name=un(c['name']['2']), name_uk=un(c['name']['3']), qty=c['quantity'], old=md(un(c['desc']['2'])), old_uk=md(un(c['desc']['3'])), db=[[a[2], un(a[3])] for a in c['attrs'] if str(a[1]) == '2'])
    for l in ('ru', 'ua'):
        f = '%s/site/%s/%s.html' % (W, l, k)
        if os.path.exists(f):
            o[l] = page(f)
            if o[l]['sku'].upper() != k.upper(): print('SKU', p, k, o[l]['sku'])
            st[l + ' pages'] += 1; st[l + ' with text'] += len(o[l]['text']) > 40; st[l + ' with photo'] += bool(o[l]['pics'])
    if k in FD: o['feed'] = FD[k]; st['feed'] += 1; st['feed with text'] += len(FD[k]['text']) > 40
    st['cards'] += 1; st['no text anywhere'] += not any(len(o.get(x, {}).get('text', '')) > 40 for x in ('ru', 'ua', 'feed')); F[p] = o
json.dump(F, open(W + '/facts.json', 'w'), ensure_ascii=False); print(dict(st))
