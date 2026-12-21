#!/usr/bin/env python3
"""final_attrs.py <work dir>: attrs.json -> final_attrs.json: pid -> [[attribute id or "", RU name, UK name, ru, uk, source]] (only new or changed rows)
A name that is not in the DB becomes an attribute only on 3+ cards; the rest is collected in "additional characteristics" (id 664). digest.txt = all values by name."""
import collections, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from textspec import C, fix, low; import tidy
W = sys.argv[1]; O = json.load(open(W + '/attrs.json')); ID = {}
nk = lambda s: re.sub(r'[\s,.:;\'"`()/-]+', '', s.lower().replace('\u0451', '\u0435'))
for l in open(W + '/all_attrs_ls.tsv', encoding='utf-8'):
    i, r, u, c = l.rstrip('\n').split('\t')
    if int(c) and int(c) > ID.get(nk(r), (0,))[0]: ID[nk(r)] = (int(c), i, r, u)
AL = {}
for l in open(os.path.join(H, 'name_alias.tsv'), encoding='utf-8'):
    if l.strip() and l[0] != '#': a, r, u = l.rstrip('\n').split('\t'); AL[a] = (r, u)
cnt = collections.Counter(); R = {}; MS = json.load(open(W + '/makerspec.json')); A = json.load(open(W + '/cards_ls_0.json')); WORD = re.compile('[\u0410-\u044f\u0401\u0451]{3,}')
for p, a in O.items():
    R[p] = []; t = MS.get(p, {}).get('title', ''); keys = {x[0] for x in a}
    old = next((x for x in a if x[0] == 'drv_type'), None)
    if old or ('drv_size' in keys and 'len_shaft' in keys and re.search(r'screwdriver|S/D|driver', t, re.I)):
        d = tidy.bycode(MS.get(p, {}).get('slug', '')) or tidy.drv(old[3] if old else '') or tidy.drv(re.sub(r'[A-Z0-9]+-[A-Z0-9.-]+', '', t))
        if d and old: old[3:5] = d
        elif d: a.append(['drv_type', C['drv_type']['ru'], C['drv_type']['uk'], d[0], d[1], 'maker'])
    for k, rn, un, r, u, s in a:
        if not k and not s.startswith('db'):
            rn, un = AL.get(low(rn), (rn, un)); rn, un = fix(rn, 'ru'), fix(un, 'uk'); rn, un = rn[:1].upper() + rn[1:], un[:1].upper() + un[1:]
        i = s.split()[0][3:] if s.startswith('db') else C[k]['id'] if k and C[k]['id'] != '-' else ''
        if not i and nk(rn) in ID: i, rn, un = ID[nk(rn)][1:]
        if s == 'db:' + i: continue  # untouched row
        if not k and not WORD.search(rn): continue  # a row of a size table, not a name
        r, u = tidy.pair(k, r, u); un = fix(un, 'uk')
        R[p].append([i, rn, un, r, u, s]); cnt[rn] += not i
F, st, dig = {}, collections.Counter(), collections.defaultdict(list)
for p, a in R.items():
    o, ex, seen = [], [], {}
    for i, rn, un, r, u, s in a:
        if not r or not u: st['empty'] += 1; continue
        if not i and cnt[rn] < 3: ex.append((rn, un, r, u)); continue
        if (i or rn) in seen:  # two lines of the text under one attribute
            y = o[seen[i or rn]]
            if low(r) not in low(y[3]): y[3] += '; ' + r; y[4] += '; ' + u
            continue
        seen[i or rn] = len(o); o.append([i, rn, un, r, u, s])
    if ex:
        r, u = '; '.join('%s: %s' % (a, c) for a, b, c, d in ex), '; '.join('%s: %s' % (b, d) for a, b, c, d in ex)
        o.append(['664', '\u0414\u043e\u043f\u043e\u043b\u043d\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0435 \u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0438', '\u0414\u043e\u0434\u0430\u0442\u043a\u043e\u0432\u0456 \u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0438', r, u, 'extra'])
    if o: F[p] = o
    for x in o: st['rows'] += 1; dig[x[0] + '|' + x[1] + '|' + x[2]].append((x[3], x[4], p, x[5]))
json.dump(F, open(W + '/final_attrs.json', 'w'), ensure_ascii=False); st['cards'] = len(F)
for p, o in F.items():
    for x in o: x[4] = x[4].replace(" '", "'")
st['same RU=UK words'] = sum(1 for o in F.values() for x in o if x[3] == x[4] and re.search('[\u044b\u044d\u0451\u044a]', x[3])); st['new names'] = sum(1 for k in dig if k[0] == '|')
with open(W + '/digest.txt', 'w') as f:
    for k, v in sorted(dig.items(), key=lambda z: -len(z[1])):
        f.write('### %s (%d)\n' % (k, len(v))); g = collections.defaultdict(list); [g[(a, b)].append(p) for a, b, p, s in v]
        for (a, b), ps in sorted(g.items()):
            if re.fullmatch(r'[\d.,\s\u00b1~x\u00d8-]+', a) and a == b: continue
            f.write('%s%s %s%s\n' % (ps[0], '+%d' % (len(ps) - 1) if len(ps) > 1 else '', a, ' | ' + b if a != b else ''))
print(dict(st))
