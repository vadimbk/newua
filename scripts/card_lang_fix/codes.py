#!/usr/bin/env python3
"""UK names/metas whose INTERTOOL article number was spelled out in words by an old machine translation: take the code from the upc
(INT-XX-NNNN), confirmed by the RU name. Output data/codes_out.json in the out.json format. Usage: codes.py <dump.jsonl>"""
import json, re, sys, html, collections
from lang import *
VAL = [('тисяч', 1000), ('двадцят', 20), ('тридцят', 30), ('тринадцят', 13), ('чотирнадцят', 14), ("п'ятнадцят", 15), ('шістнадцят', 16), ('сімнадцят', 17),
       ('вісімнадцят', 18), ("дев'ятнадцят", 19), ('одинадцят', 11), ('дванадцят', 12), ('сорок', 40), ("п'ятдесят", 50), ("п'ятьдесят", 50), ('шістдесят', 60), ('шістьдесят', 60),
       ('сімдесят', 70), ('вісімдесят', 80), ("дев'яност", 90), ('двіст', 200), ('двохсот', 200), ('трист', 300), ('трьохсот', 300), ('чотирист', 400), ('чотирест', 400), ('чотирьохсот', 400), ("п'ятсот", 500), ('шістсот', 600), ('шістьсот', 600), ('шiстсот', 600), ('сімсот', 700),
       ('вісімсот', 800), ("дев'ятсот", 900), ('десят', 10), ('сто', 100), ('нуль', 0), ('один', 1), ('одн', 1), ('дв', 2), ('три', 3), ('трьо', 3), ('чотир', 4), ("п'ят", 5), ('шіст', 6), ('сім', 7), ('сьом', 7), ('вісім', 8), ('восьм', 8), ("дев'ят", 9)]
AP = r"(?:'|&#39;|&#039;|\u2019)"
NUM = '(?:' + '|'.join(w.replace("'", AP) for w, _ in VAL) + r")[а-яіїєґ]*"
def number(t):
    """value of a Ukrainian number written in words, None when a word is unknown"""
    n = cur = 0
    for w in re.split(r'[\s-]+', re.sub(AP, "'", t.lower()).strip()):
        v = next((v for p, v in VAL if w.startswith(p)), None)
        if v is None: return None
        if v == 1000: n += (cur or 1) * 1000; cur = 0
        else: cur += v
    return n + cur
R = collections.defaultdict(dict)
for l in open(sys.argv[1], encoding='utf8'):
    r = json.loads(l); R[str(r['i'])][str(r['l'])] = r
out = {}; odd = []
for i, two in R.items():
    if '3' not in two or '2' not in two: continue
    for f, col in (('n', 'name'), ('t', 'meta_title'), ('m', 'meta_description')):
        t = two['3'][f]; v = t
        for x in reversed(list(re.finditer(r'\b([A-ZА-Я]{2})-(%s(?:[\s-]+%s)*)' % (NUM, NUM), t))):
            codes = {re.sub(r'(?<=\d) (?=\d)', '', c) for c in re.findall(r'\b%s-\d[\d ]*\d' % x.group(1), html.unescape(two['2']['n']))}
            good = [c for c in codes if int(re.sub(r'\D', '', c)) == number(x.group(2))]
            if len(good) != 1: odd.append((i, col, x.group(0), number(x.group(2)), codes)); continue
            v = v[:x.start()] + good[0] + v[x.end():]
        if v != t: out.setdefault(i + '/3', {})[col] = {'old': t, 'new': v}
json.dump(out, open(D + 'codes_out.json', 'w'), ensure_ascii=False)
print('cards', len(out), 'fields', sum(map(len, out.values())), 'odd', len(odd)); [print('  ODD', *o) for o in odd[:20]]
for k in list(out)[::max(1, len(out) // 14)]: print(k, *(v['old'][-75:] + ' => ' + v['new'][-40:] for c, v in out[k].items() if c == 'name'))
