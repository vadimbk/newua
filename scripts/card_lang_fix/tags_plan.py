#!/usr/bin/env python3
"""Build data/tags/plan.json = [[product_id, language_id, old tag, new tag], ...] from a tag dump, the AI Studio word map and tags_dict.py.
Usage: tags_plan.py <dump.jsonl> [-v N]"""
import json, re, sys, os, collections, random
from tags_dict import G, F, BEFORE, AFTER, MASC
D = os.path.dirname(os.path.abspath(__file__)) + '/data/tags/'
M = json.load(open(D + 'map.json')); FULL = json.load(open(D + 'full.json')); W = re.compile("[а-яіїєґё]+(?:['\u2019\u02bc][а-яіїєґё]+)*", re.I)
UK = {**M['ru-uk'], **G}
def cap(src, t): return t[0].upper() + t[1:] if src[0].isupper() and not src.isupper() else t
def sub(t, f):
    """replace word number i by f(i, word)"""
    i = [-1]
    def g(m): i[0] += 1; n = f(i[0], m.group(0).lower()); return cap(m.group(0), n) if n else m.group(0)
    return W.sub(g, t)
used = collections.Counter(); plan = []
def uk(t, r):
    for a, b in BEFORE.items(): t = t.replace(a, b)
    A, B = (r or '').split(','), t.split(',')
    if len(A) == len(B):
        for k in range(len(B)):
            x = [w.lower() for w in W.findall(A[k])]
            if len(x) == len(W.findall(B[k])): B[k] = sub(B[k], lambda i, w: F.get(x[i], {}).get(w))
    t = sub(','.join(B), lambda i, w: UK.get(w))
    for a, b in AFTER.items(): t = t.replace(a, b)
    return re.sub(r'(пензель, )(%s)(?=[, ])' % '|'.join(MASC), lambda m: m.group(1) + MASC[m.group(2)], t)
for l in open(sys.argv[1], encoding='utf8'):
    j = json.loads(l); p = int(j['id'])
    for lang, old in ((2, j['rt'] or ''), (3, j['ut'] or '')):
        k = f'{p}/{lang}'; new = FULL.get(k) or (old and (uk(old, j['rt']) if lang == 3 else sub(old, lambda i, w: M['uk-ru'].get(w))))
        if new != old: plan.append([p, lang, old, new])
json.dump(plan, open(D + 'plan.json', 'w'), ensure_ascii=False, indent=0)
print('plan', len(plan), collections.Counter(x[1] for x in plan))
if '-v' in sys.argv:
    random.seed(5)
    for p, l, o, n in random.sample(plan, min(len(plan), int(sys.argv[sys.argv.index('-v') + 1]))): print(f'{p}/{l}\n  - {o[:170]}\n  + {n[:170]}')
