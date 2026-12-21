#!/usr/bin/env python3
"""name_check.py <out.tsv>: every number with a unit in the card name (RU) against the attribute table of the card, and RU numbers against UK numbers. Read only"""
import collections, html, json, re, sys
A = {}; F = {}
for w in ('yato', 'vorel'): A.update(json.load(open('save/%s_20261221/before_ls_dump.json' % w))); F.update(json.load(open('save/%s_20261221/attrs_final.json' % w)))
dec = lambda s: html.unescape(html.unescape(s or '')); fl = lambda s: float(s.replace(',', '.'))
KIND = [('W', r'\u043a?\u0412\u0442', '\u043e\u0449\u043d'), ('V', r'\u0412(?!\u0442)|V(?!-)', '\u0430\u043f\u0440\u044f\u0436|\u0438\u0442\u0430\u043d\u0438\u0435'), ('Nm', r'\u041d\u043c|Nm|\u041d\u00b7\u043c', '\u043e\u043c\u0435\u043d\u0442|\u0443\u0441\u0438\u043b|\u0423\u0441\u0438\u043b'), ('kg', r'\u043a\u0433|\u0433(?!\\w)', '\u0412\u0435\u0441|\u041c\u0430\u0441\u0441|\u0430\u0433\u0440\u0443\u0437|\u043f\u043e\u0434\u044a\u0435\u043c|\u0441\u0438\u043b|\u0421\u0438\u043b'),
        ('Ah', r'\u0410\u0447|\u0410\u00b7\u0447|\u0410\*\u0447|\u043c\u0410\u0447|\u0410\u0433\u043e\u0434|\u0410\u0413', '\u043c\u043a\u043e\u0441\u0442'), ('l', r'\u043b(?!\\s*/|\\w)', '\u0431\u044a\u0435\u043c|\u043c\u043a\u043e\u0441\u0442'), ('J', r'\u0414\u0436', '\u043d\u0435\u0440\u0433'), ('m', r'\u043c(?![\\w\u00b2\u00b3])', '\u043b\u0438\u043d|\u0410\u0437\u043c\u0435\u0440|\u0430\u0437\u043c\u0435\u0440|\u0430\u043f\u0430\u0437\u043e\u043d|\u0430\u0434\u0438\u0443\u0441|\u0430\u043b\u044c\u043d\u043e\u0441\u0442'),
        ('mm', r'\u043c\u043c(?!\u00b2)', '.'), ('cm', r'\u0441\u043c(?![\u00b3\u00b2])', '.'), ('lm', r'[\u043bL][\u043cm]\b', '\u043e\u0442\u043e\u043a'), ('bar', r'[Bb]ar|\u0431\u0430\u0440|MPa|\u041c\u041f\u0430', '\u0430\u0432\u043b\u0435\u043d|\u0438\u0430\u043f\u0430\u0437'), ('pcs', r'\u0448\u0442|\u0435\u0434|\u043f\u0440\u0435\u0434\u043c|\u044d\u043b\u0435\u043c', '\u043e\u043b\u0438\u0447\u0435\u0441\u0442|\u043e\u043c\u043f\u043b')]
O = []; c = collections.Counter(); nums = lambda t: [fl(x) for x in re.findall(r'\d+(?:[.,]\d+)?', t)]
for p, a in A.items():
    n = re.sub(r'(?:V|YT|YG|T|\u0422)-\s?\d[\w-]*|\b\d{5}\b', ' ', dec(a['name']['2'])); L = F[p]; out = []
    if not L: continue
    al = nums(' '.join(x[0] + ' ' + x[2] for x in L))
    for k, u, at in KIND:
        rows = [x for x in L if re.search(at, x[0])]
        if not rows: continue
        for m in re.finditer(r'(\d+(?:[.,]\d+)?)\s*(?:' + u + r')(?!\w)', n):
            v = fl(m.group(1)); h = al if k in ('mm', 'cm') else nums(' '.join(x[2] for x in rows))
            if not any(abs(v * f - i) <= .02 * max(i, .001) for i in h for f in (1, 10, .1, 1000, .001, 100, .01, 25.4, 1 / 25.4, 9.81, 1 / 9.81)): out.append('%s=%s' % (k, m.group(0)))
    sq = [x[2] for x in L if x[0] in ('\u0420\u0430\u0437\u043c\u0435\u0440 \u0434\u0435\u0440\u0436\u0430\u0442\u0435\u043b\u044f \u0438\u043d\u0441\u0442\u0440\u0443\u043c\u0435\u043d\u0442\u0430', '\u041f\u0440\u0438\u0441\u043e\u0435\u0434\u0438\u043d\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0439 \u043a\u0432\u0430\u0434\u0440\u0430\u0442', '\u0420\u0430\u0437\u043c\u0435\u0440 \u0434\u0435\u0440\u0436\u0430\u0442\u0435\u043b\u044f')]; q = re.findall(r'(\d/\d+)', n)
    if sq and q and not any(i in ' '.join(x[2] for x in L) for i in q): out.append('inch=%s' % q)
    for m in re.finditer('(?:\u041c|M)\\s*=?\\s*(\\d+(?:[.,]\\d+)?)|\\b(?:PH|PZ|T|\u0422|E|\u0415|SL|HEX)\\s?(\\d+(?:[.,]\\d+)?)\\b', n):
        v = fl(m.group(1) or m.group(2))
        if not any(abs(v - i) < .02 for i in al): out.append('size=%s' % m.group(0))
    r, k = sorted(nums(dec(a['name']['2']))), sorted(nums(dec(a['name']['3'])))
    if r != k: out.append('RU/UK %s / %s' % (sorted((collections.Counter(r) - collections.Counter(k)).elements()), sorted((collections.Counter(k) - collections.Counter(r)).elements())))
    if out: O.append((p, a['quantity'], '; '.join(out), dec(a['name']['2']))); c.update({re.sub('[= ].*', '', o) for o in out})
open(sys.argv[1], 'w').write('\n'.join('\t'.join(map(str, o)) for o in O)); print(len(O), dict(c))
