#!/usr/bin/env python3
"""feedparams.py CODE.. - print RU/UA <param> lists of Intertool feed offers (feed/ru.xml, feed/ua.xml), by vendorCode."""
import sys, xml.etree.ElementTree as ET
codes = set(sys.argv[1:]); res = {}
for lang in ('ru', 'ua'):
    for ev, el in ET.iterparse('feed/%s.xml' % lang):
        if el.tag == 'offer':
            vc = (el.findtext('vendorCode') or '').strip()
            if vc in codes:
                res.setdefault(vc, {})[lang] = [(p.get('name'), p.get('unit'), (p.text or '').strip()) for p in el.findall('param')]
            el.clear()
for vc in sys.argv[1:]:
    print('==', vc)
    ru, ua = res.get(vc, {}).get('ru', []), res.get(vc, {}).get('ua', [])
    for i in range(max(len(ru), len(ua))):
        print('  RU', ru[i] if i < len(ru) else '-'); print('  UA', ua[i] if i < len(ua) else '-')
