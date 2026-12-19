#!/usr/bin/env python3
"""feed_json.py out.json - vendorCode -> {ru: [[name, unit, text]..], ua: [...]} for all offers of feed/ru.xml + feed/ua.xml"""
import sys, json, xml.etree.ElementTree as ET
res = {}
for lang in ('ru', 'ua'):
    for ev, el in ET.iterparse('feed/%s.xml' % lang):
        if el.tag == 'offer':
            vc = (el.findtext('vendorCode') or '').strip()
            res.setdefault(vc, {})[lang] = [[p.get('name') or '', p.get('unit') or '', (p.text or '').strip()] for p in el.findall('param')]
            el.clear()
json.dump(res, open(sys.argv[1], 'w'), ensure_ascii=False)
print(len(res), 'offers')
