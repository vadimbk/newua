#!/usr/bin/env python3
"""our cards <-> hoegert.com products by article, <-> eopt feed by EAN and article. Writes match.json, prints the coverage."""
import json, re, html, glob, os, sys, collections
import xml.etree.ElementTree as ET
W = sys.argv[1]; os.chdir(W + '/maker')
D = json.load(open('../dump_ls_1.json')); C = {}
for f in sorted(glob.glob('api/p*.json')):
    for p in json.load(open(f)): C[p['id']] = p
def art(s):
    m = re.search(r'\(+([^()]+)\)\s*$', html.unescape(html.unescape(s)).strip()); return m[1].strip().upper() if m else ''
norm = lambda s: re.sub(r'[^A-Z0-9]', '', s.upper().translate(str.maketrans('АВСЕНКМОРТХ', 'ABCEHKMOPTX')))
S = collections.defaultdict(list)
for p in C.values(): S[norm(p['sku'] or '')].append(p['id'])
F = {}; FA = {}; FC = collections.defaultdict(set)
for o in ET.parse('../eopt_feed.xml').getroot().iter('offer'):
    r = dict(url=o.findtext('url').strip(), code=(o.findtext('code') or '').strip(), sku=(o.findtext('sku') or '').strip()); F.setdefault(r['sku'], r); FA.setdefault(norm(r['code']), r); FC[r['sku']].add(norm(r['code']))
M = {}; how = collections.Counter(); miss = collections.Counter(); ex = []
for pid, d in D.items():
    a = art(d['name']['3']) or art(d['name']['2']); n = norm(a); hit = S.get(n); w = 'exact'
    if not hit:
        m = re.match(r'^(.+?)-([A-Z0-9/]+)$', a); hit, w = (S.get(norm(m[1])), 'parent') if m else (None, '')
    kit = re.match(r'^N\d*_', a)                     # N_/N1_ = a set of two or more articles, never the single product
    if kit: hit = None
    elif not hit:                                    # a size the maker no longer lists: the same model and colour in another size gives texts and photos, not sizes
        m = re.match(r'^(HT5K\d+(?:-\d)?)-[A-Z0-9/-]+$', a); s = [i for i in C if m and re.match(re.escape(m[1]) + r'-(?!\d-)[A-Z0-9/-]+$', C[i]['sku'].upper())]
        if s: hit, w = s[:1], 'sibling'
        elif re.search(r'[_.]\d*$|^\.', a) and norm(re.sub(r'^\.|[_.]\d*$', '', a)) in S: hit, w = S[norm(re.sub(r'^\.|[_.]\d*$', '', a))], 'suffix'
    ean = d['upc'].strip()[4:].split('-')[0]                 # upc BOC-<EAN> or, for an EAN the feed gives to several articles, BOC-<EAN>-<article>
    f = FA.get(n) if len(FC.get(ean, ())) > 1 else F.get(d['upc'].strip()[4:]) or FA.get(n)
    M[pid] = dict(art=a, maker=hit or [], how='set' if kit else w if hit else '', eopt=f['url'] if f else ''); how['set' if kit else w if hit else 'none', bool(f)] += 1
    if not hit: miss[a[:4]] += 1; ex.append(a)
# a set (N_/N1_ clothing) without its own eopt page takes the page of a size sibling set; build.py replaces the size (eopt_size)
# Only paired sizes ("XL-2XL", "M-L"): a single size ("L") would also match inside other words of the page.
SETSIZE = re.compile(r'^(N\d*_HT\d[A-Z]\d+(?:-\d)?)-((?:\d?X{0,3}[SML]|\d?XL)-(?:\d?X{0,3}[SML]|\d?XL))$')
for pid, m in M.items():
    k = SETSIZE.match(m['art'])
    if m['how'] != 'set' or m['eopt'] or not k: continue
    for q in sorted(M, key=int):
        s2 = SETSIZE.match(M[q]['art'])               # the same base article, another paired size, a page of its own (never a borrowed one)
        if q != pid and M[q]['how'] == 'set' and M[q]['eopt'] and 'eopt_size' not in M[q] and s2 and s2[1] == k[1] and s2[2] != k[2]:
            m['eopt'] = M[q]['eopt']; m['eopt_size'] = [s2[2], k[2]]; print('set', m['art'], 'takes the eopt page of', M[q]['art']); break
json.dump(M, open('match.json', 'w'), ensure_ascii=False)
print(len(C), 'maker products; types', collections.Counter(p['type'] for p in C.values()), 'without sku', sum(not p['sku'] for p in C.values()), 'dup sku', sum(len(v) > 1 for k, v in S.items() if k))
print('match, in feed:', dict(how)); print('no maker page by prefix', miss.most_common(12)); print(ex[::60]); print('no article', sum(not m['art'] for m in M.values()))
used = {i for m in M.values() for i in m['maker']}
pdf = lambda p: {m[1].upper(): m[0] for m in re.finditer(r'https?://[^\s\]<&]+?_(UA|UK|RU|PL|EN)(?:[-_]\d+)*\.pdf', html.unescape(p['description']), re.I)}
P = {i: pdf(C[i]) for i in used}; print('used maker products', len(used), 'with pdf', collections.Counter(k for v in P.values() for k in v), 'none', sum(not v for v in P.values()))
print('photos', sum(len(C[i]['images']) for i in used), collections.Counter(min(len(C[i]['images']), 8) for i in used)); print('attrs per product', collections.Counter(min(len(C[i]['attributes']), 12) for i in used))
