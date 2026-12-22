#!/usr/bin/env python3
"""parse_feed.py <toptul_feed.xml> <out.json>
Prom feed toptul.online -> {vendorCode: {id, name, name_ua, vendor, category, desc, desc_ua, params [[name, unit, value]], pictures}}.
Params are Russian only in this feed. Several offers with one vendorCode are kept as a list."""
import json, sys, collections
import xml.etree.ElementTree as ET

src, outp = sys.argv[1:3]
root = ET.parse(src).getroot()
cats = {c.get('id'): c.text for c in root.iter('category')}
out = collections.defaultdict(list)
for o in root.iter('offer'):
    g = lambda t: (o.findtext(t) or '').strip()
    code = g('vendorCode')
    if not code:
        continue
    out[code].append({'id': o.get('id'), 'available': o.get('available'), 'name': g('name'), 'name_ua': g('name_ua'),
                      'vendor': g('vendor'), 'category': cats.get(g('categoryId'), g('categoryId')), 'country': g('country_of_origin'),
                      'desc': g('description'), 'desc_ua': g('description_ua'),
                      'params': [[p.get('name'), p.get('unit') or '', (p.text or '').strip()] for p in o.findall('param')],
                      'pictures': [p.text.strip() for p in o.findall('picture') if p.text]})
json.dump(out, open(outp, 'w'), ensure_ascii=False)
print('offers', sum(len(v) for v in out.values()), 'codes', len(out), 'codes with several offers', sum(1 for v in out.values() if len(v) > 1))
