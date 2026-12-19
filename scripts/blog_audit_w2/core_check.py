"""Semantic core guard: old vs new article HTML. Usage: python3 -I core_check.py old.html new.html [extra phrases file]"""
import re, sys, html as H
from collections import Counter
old, new = (open(p, encoding='utf-8').read() for p in sys.argv[1:3])
extra = [l.strip() for l in open(sys.argv[3], encoding='utf-8')] if len(sys.argv) > 3 else []
def plain(s): return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', s))).lower()
def words(s): return re.findall(r'[\w-]+', plain(s))
bad = 0
h2o, h2n = re.findall(r'<h2>(.*?)</h2>', old), re.findall(r'<h2>(.*?)</h2>', new)
print('H2 identical:', h2o == h2n); bad += h2o != h2n
io, inn = re.findall(r'<img[^>]+>', old), re.findall(r'<img[^>]+>', new)
miss = [i for i in io if i not in inn]; print('images kept:', not miss, miss); bad += bool(miss)
lk = lambda s: Counter((a, re.sub(r'\s+', ' ', plain(t)).strip()) for a, t in re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', s))
lo, ln = lk(old), lk(new)
for k, c in lo.items():
    if ln[k] < c: print('LINK lost:', k, c, '->', ln[k]); bad += 1
po, pn = plain(old), plain(new)
for ph in extra:
    if not ph: continue
    a, b = po.count(ph.lower()), pn.count(ph.lower())
    if b < a: print('PHRASE fewer: %r %d -> %d' % (ph, a, b)); bad += 1
wo, wn = words(old), words(new)
import os
KEY = re.compile(os.environ.get('CORE_KEY') or r'830|мультиметр|мультиметр|ток|диапазон|щуп|прибор|тестер|вимір|струм|прилад|діапазон|напря|напру')
STOP = set('и или в во на а с со к по о от до для из за не но же то это как что который которая которые которое знак при -'.split())
for n in (1, 2, 3):
    co = Counter(tuple(wo[i:i + n]) for i in range(len(wo) - n + 1))
    cn = Counter(tuple(wn[i:i + n]) for i in range(len(wn) - n + 1))
    for g, c in co.items():
        if any(KEY.search(w) for w in g) and g[0] not in STOP and g[-1] not in STOP and not any(len(w) == 1 and w.isascii() for w in g) and cn[g] < c:
            print('NGRAM fewer: %r %d -> %d' % (' '.join(g), c, cn[g])); bad += 1
print('length chars: %d -> %d' % (len(po), len(pn)))
print('RESULT:', 'OK' if not bad else 'FAIL %d' % bad)
