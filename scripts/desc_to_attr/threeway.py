#!/usr/bin/env python3
"""threeway.py <journal root> <ls.json> <prod.json> <plan.json>: what the YATO work changed on ls and is not on prod yet.
Base = state of ls before the first write, from the journals. Prod value = base -> take ls; prod value changed by somebody -> conflict, prod stays."""
import collections, glob, html, json, re, sys
R, L, P = sys.argv[1], json.load(open(sys.argv[2])), json.load(open(sys.argv[3])); u = lambda s: html.unescape(html.unescape(s or '')); key = lambda s: re.sub(r'\s+', ' ', u(s)).strip()
ts = lambda f: re.search(r'(\d{8}_\d{6})', f).group(1); snap = {}
for f in sorted(glob.glob(R + '/ls_*/*before_*.json') + glob.glob(R + '/align/align_before_*.json'), key=ts):
    for p, c in json.load(open(f)).items():
        if p in snap: continue
        a = collections.defaultdict(dict)
        for r in c.get('attrs') or []: a[r['attribute_id']][r['language_id']] = r['text']
        snap[p] = dict(ts=ts(f), desc=c.get('desc'), attrs=dict(a) if 'attrs' in c else None)
names = {a: dict(n) for a, n in L['names'].items()}; merges = []
for f in sorted(glob.glob(R + '/../attr_merge_20261221/*.json'), key=ts):
    j = json.load(open(f)); x = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in j['product_attribute']: x[str(r['product_id'])][str(r['attribute_id'])][str(r['language_id'])] = r['text']
    for r in j['attribute_description']: names.setdefault(str(r['attribute_id']), {}).setdefault(str(r['language_id']), r['name'])
    merges.append((ts(f), x))
units = [(ts(f), json.load(open(f))['rows']) for f in glob.glob(R + '/ls_units/*.json')]; nb = {}
for f in sorted(glob.glob(R + '/ls_names/*.json'), key=ts):
    for p, l, fld, old, new in json.load(open(f)): nb.setdefault((p, l, fld), old)
pair = lambda a, n: (key(n.get(a, {}).get('2')), key(n.get(a, {}).get('3')))
def base(p):
    s = snap.get(p); c = L['cards'][p]; t = s['ts'] if s else '99999999_999999'
    d = dict(s['desc']) if s and s['desc'] else {l: v[2] for l, v in c['d'].items()}; a = {k: dict(v) for k, v in ((s['attrs'] if s and s['attrs'] is not None else c.get('a') or {})).items()}
    for w, r in units:
        if w < t:
            for x in r:
                if str(x['p']) == p: a[str(x['a'])] = {k: v for k, v in x['old'].items()}
    for w, x in reversed(merges):
        if w < t:
            for k, v in x.get(p, {}).items(): a[k] = dict(v)
    for l in '23':
        if (p, l, 'description') in nb and not s: d[l] = nb[p, l, 'description']
    return d, a
lines = lambda s: [re.sub(r'\s+', ' ', x).strip() for x in re.sub('<[^>]+>', '\n', u(s)).split('\n') if x.strip()]
def only_removed(ls, prod):
    """the ls text is the prod text without some lines: the edit made on prod is on ls too"""
    return not collections.Counter(lines(ls)) - collections.Counter(lines(prod))
KEEP = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else {}  # pid -> {lang: [[ls wording, prod wording]]}: the prod wording and name stay
plan = {}; conf = []; st = collections.Counter(); norm = lambda s: re.sub(r'\s+', ' ', u(s)).strip()
for p, c in L['cards'].items():
    q = P['cards'].get(p)
    if not q: conf.append(['NO CARD', p]); continue
    bd, ba = base(p); o = dict(desc={}, name={}, set=[], delete=[])
    for l in '23':
        x, y = c['d'][l][2], q['d'][l][2]
        if u(x) != u(y):
            for a, b in KEEP.get(p, {}).get(l, []): x = x.replace(a, b)
            if norm(y) == norm(bd.get(l)) or only_removed(x, y): o['desc'][l] = x; st['desc'] += 1
            else: conf.append(['DESC', p, l])
        for i, f in ((0, 'name'), (1, 'meta_title')):
            if u(c['d'][l][i]) != u(q['d'][l][i]):
                if (p, l, f) in nb and norm(nb[p, l, f]) == norm(q['d'][l][i]): o['name'].setdefault(l, {})[f] = c['d'][l][i]; st[f] += 1
                elif p not in KEEP: conf.append([f.upper(), p, l, q['d'][l][i], c['d'][l][i]])
    M = {pair(a, L['names']): (a, v) for a, v in (c.get('a') or {}).items()}; Q = {pair(a, P['names']): (a, v) for a, v in (q.get('a') or {}).items()}; B = {pair(a, names): v for a, v in ba.items()}; n = lambda v: {l: norm(t) for l, t in v.items()}
    for k, (a, v) in M.items():
        if k in Q and n(Q[k][1]) == n(v): continue
        strip = lambda v: {l: re.sub(r'\s*\u043c\u043c$', '', t) for l, t in n(v).items()}
        if k in Q and (k not in B or n(Q[k][1]) != n(B[k])) and strip(Q[k][1]) != strip(v): conf.append(['ATTR', p, k, B.get(k), Q[k][1], v]); continue
        if k not in Q and k in B: conf.append(['ATTR gone on prod', p, k, B[k], v]); continue
        o['set'].append([a, k[0], k[1], v]); st['attr change' if k in Q else 'attr add'] += 1
    for k, (a, v) in Q.items():
        if k in M: continue
        if k in B and n(B[k]) == n(v): o['delete'].append([a, k[0], k[1], v]); st['attr delete'] += 1
        else: conf.append(['ATTR only on prod', p, k, v, B.get(k)])
    if any(o.values()): plan[p] = o
json.dump(plan, open(sys.argv[4], 'w'), ensure_ascii=False); json.dump(conf, open(sys.argv[4] + '.conflicts', 'w'), ensure_ascii=False, indent=0)
print(len(plan), 'cards', dict(st)); print('conflicts', collections.Counter(x[0] for x in conf)); print(*[json.dumps(x, ensure_ascii=False)[:330] for x in conf[:45]], sep='\n')
