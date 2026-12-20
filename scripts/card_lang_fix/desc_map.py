#!/usr/bin/env python3
"""Build desc_words_map.json from the AI Studio answers (answers.json) and the hand corrections (desc_fix.txt). Prints what must not pass:
Russian letters in the result, an unanswered word."""
import json, os, re
from tags_dict import G
H = os.path.dirname(os.path.abspath(__file__)); D = H + '/data/desc_words/'
F = {}
for l in open(H + '/desc_fix.txt', encoding='utf8'):
    if l.strip() and l[0] != '#': k, v = l.rstrip('\n').split(' =', 1); F[k.strip()] = v.strip()
W = json.load(open(D + 'words.json')); A = json.load(open(D + 'answers.json')); M = {}; miss = 0
for x in W:
    a = A.get(x['id'])
    if not a: miss += 1; continue
    assert a['w'] == x['w'], x
    if a['t'] and a['t'] != x['w']: M[x['w']] = a['t']
for k, v in {**json.load(open(H + '/data/tags/map.json'))['ru-uk'], **G}.items():
    if k in json.load(open(D + 'known.json')): M[k] = v   # words already checked for the tags
cand = {x['w'] for x in W} | set(json.load(open(D + 'known.json')))
amb = []
for k, v in F.items():
    p = k.split()
    if len(p) == 1: M[k] = v or k; continue
    star = [x[0] == '*' for x in p]; p = [x.lstrip('*') for x in p]; k = ' '.join(p)
    first = star[0] if any(star) else p[0] in cand
    if not any(star) and first == (p[1] in cand): amb.append(k); continue   # mark the word to change with "*"
    M[k + '>' if first else '<' + k] = v or p[0 if first else 1]   # an unchanged word still has to win over the plain entry
M = {k: v for k, v in M.items() if k != v}
bad = {k: v for k, v in M.items() if re.search('[ыэёъ<>]', v)}
json.dump({k: v for k, v in M.items() if k not in bad}, open(H + '/desc_words_map.json', 'w'), ensure_ascii=False, indent=0)
print('map', len(M), 'manual', len(F), 'unanswered', miss, 'BAD', bad, 'MARK WITH *', amb)
