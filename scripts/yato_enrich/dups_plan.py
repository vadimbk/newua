#!/usr/bin/env python3
"""dups_plan.py <dump of now> ..: pairs of cards of one product -> save/yato_20261221/dups_plan.json for dups_merge.php. keep = the card with sales, then views; new = the pair card of 2026 whose price and stock are the live ones"""
import json, os, re, sys
sys.path.insert(0, 'scripts/unit_enrich'); from imgsim import sim
src = open('scripts/yato_enrich/photos.py').read(); from PIL import Image, ImageStat; import math
exec(src[src.index('def flat(im)'):src.index('def rot(a)')])
A = {}; [A.update(json.load(open(f))) for f in sys.argv[1:]]
P = [(880031, 436, 0), (879328, 879329, 0), (879585, 7789463, 0), (7789134, 7804495, 0), (7789171, 7789157, 0), (7789238, 7809069, 1), (7789325, 7809070, 1), (7789479, 7809077, 1), (7789584, 7789512, 0), (7789892, 7804490, 0),
     (7795358, 7809087, 1), (7789502, 7809074, 1), (7789542, 7809073, 1), (7789643, 7809066, 1), (7789790, 7809071, 1), (7790070, 7809068, 1), (7795729, 7809088, 1)]
NOT = {'\u042d\u043a\u0440\u0430\u043d', '\u0422\u043e\u0447\u043d\u043e\u0441\u0442\u044c, \u043c\u043c', '\u041d\u0430\u043f\u0440\u044f\u0436\u0435\u043d\u0438\u0435 \u043f\u0438\u0442\u0430\u043d\u0438\u044f', '\u0420\u0430\u0437\u043c\u0435\u0440\u044b, \u043c\u043c', '\u0414\u043b\u0438\u043d\u0430 \u043d\u043e\u0436\u0430, \u0441\u043c', '\u0414\u0438\u0430\u043c\u0435\u0442\u0440 \u043a\u0440\u0443\u0433\u0430, \u043c\u043c', '\u0415\u043c\u043a\u043e\u0441\u0442\u044c \u0430\u043a\u043a\u0443\u043c\u0443\u043b\u044f\u0442\u043e\u0440\u0430'}  # the same fact under another name
O = []
for k, d, new in P:
    a, b = A[str(k)], A[str(d)]; have = {x[0] for x in a['attrs']} | {x[0] for x in a['attrs'] if 0}; nm = {x[2] for x in a['attrs'] if x[1] == '2'}
    at = [x[0] for x in b['attrs'] if x[1] == '2' and x[2] not in nm and x[2] not in NOT]
    S = [sig('html/image/' + i) for i in [a['image']] + a['images'] if i]; ph = []
    for i in [b['image']] + b['images']:
        if not i or i in [a['image']] + a['images'] + ph: continue
        s = sig('html/image/' + i)
        if s and s[3] and not any(x and x[3] and sim(x, s) >= .82 for x in S): ph.append(i); S.append(s)
    O.append(dict(keep=k, dup=d, live=new, attrs=at, photos=ph)); print(k, d, 'live price' if new else '', 'attributes', len(at), 'photos', ph)
json.dump(O, open('save/yato_20261221/dups_plan.json', 'w'))
