#!/usr/bin/env python3
"""makerspec.py <work dir>: models.json + match.tsv -> makerspec.json: pid -> {slug, title, feats, rows: [[header path, value]], kit: [[code, name]], other: [table rows that were not understood]}
Only the row of the card's own model is taken from tables of several models. English pages first, the Chinese page only when the English one has no table."""
import collections, json, re, sys
W = sys.argv[1]; D = json.load(open(W + '/models.json')); key = lambda s: re.sub(r'[^A-Z0-9.]', '', s.upper().split('(OPENS')[0])
HV = re.compile(r'^(model|item no|material|handle|hrc|hardness|application|oal|o\.a\.l|length|individ|packing|magneti|dimension|size|spec|divider|optional|replac|voltage|consumption|temperature|standard|crimp|weight|width|dia|ingredient|resistiv|band|cord|wrist|suction|lens|magnif|base|bulb|batter|bettery|light|illumin|blade|body|jaw|loading|content|surface|accessor|tip|die|working|clamping|power|fuel|time|soldering|hot|torch|quality|type|teeth|case|tank|frequency|capacity|color|package|thick|for |[a-e]$|l$|w$|h\d?$|l ?\(|w ?\(|h ?\(|\([a-l]\)|cut|strip|wire strip|bolt|copper|aluminum|hard|soft|description|usage|feature|function|no\.)', re.I)
CODE = re.compile(r'^(?=[A-Z0-9/.\-]*\d)[A-Z0-9][A-Z0-9/.\-]{3,}(?:\s*\(opens.*\))?(\s*x\s*\d+)?$', re.I)
def headers(t):
    n = 1
    while n < len(t) - 1 and sum(a == b and a != '' for a, b in zip(t[0], t[n])) >= 1 and sum(a != b for a, b in zip(t[0], t[n])) >= 1 and not re.search(r'\d', ''.join(b for a, b in zip(t[0], t[n]) if a != b)): n += 1
    return n
def path(t, n, j):
    o = []
    for i in range(n):
        c = re.sub(r'\s*/\s*', ' ', t[i][j]).strip()
        if c and c not in o: o.append(c)
    return ' > '.join(o)
SUB = re.compile(r'^(body|blade|handle|cutting edge|hard steel|soft steel|copper|magnifer|arm|base|blade holder|head|piano wire)$', re.I)
def repair(t):
    """second header row that lost its place: rowspan missing in the page"""
    if len(t) < 3 or not any(SUB.match(c) for c in t[1]): return t
    a, b = t[0], t[1]
    if a[0] != b[0] and b[0] == t[2][0]: b = [a[0]] + b[1:]  # the material cell of the data row spans up into the header
    n = [c for c in b if c]
    if len(n) < len(a) and all(SUB.match(c) for c in n) and b[:len(n)] == n:
        i = next((j for j, c in enumerate(a) if re.match('hrc|hardness', c, re.I) or j + 1 < len(a) and a[j + 1] == c), 0)
        b = a[:i] + n + a[i + len(n):]
    b = [y if SUB.match(y) or y == x else x for x, y in zip(a, b)]
    return [a, b] + t[2:]
def take(t, slug):
    """-> rows, kit, other"""
    k = key(slug); t = repair(t)
    if len(t) > 1 and len(t[0]) > 2:  # models in the columns
        hd = [key(c) for c in t[0]]
        if k in hd[1:]:
            j = hd.index(k, 1); f = 2 if j > 1 and hd[0] == hd[1] else 1; o = []
            for r in t[1:]:
                n = ' > '.join(dict.fromkeys(x for x in r[:f] if x)); 
                if n and r[j] and [n, r[j]] not in o: o.append([n, r[j]])
            return o, [], []
        if len(t[0]) == 3 and all(r[0] == r[1] or r[1] and r[2] and not re.search(r'\d', r[0]) for r in t) and sum(r[0] == r[1] for r in t) >= 1: return [[' > '.join(dict.fromkeys(r[:2])), r[2]] for r in t if r[2] and r[2] != r[0]], [], []
    if len(t) == 1: return [], [], [' | '.join(t[0])]
    if sum(bool(CODE.match(r[0])) for r in t) >= max(2, len(t) - 2) and len(t[0]) == 2 and k not in [key(r[0]) for r in t]: return [], [[re.sub(r'\s*\(opens.*?\)', '', r[0], flags=re.I), r[1]] for r in t if CODE.match(r[0])], []
    h = [c for c in t[0] if c]; hv = sum(bool(HV.match(c)) for c in h)
    if len(t[0]) == 2 and not (hv == len(h) == 2 and len(t) == 2 and not re.match('model', t[0][0], re.I)):
        if re.match(r'(model|item)', t[0][0], re.I) and not re.search(r'\d', t[0][1]):  # Model No. | Contents
            r = [x for x in t[1:] if key(x[0]) == k] or (t[1:] if len(t) == 2 else []); return [[t[0][1], x[1]] for x in r], [], [] if r else [' | '.join(x) for x in t]
        return [[r[0], r[1]] for r in t if r[0] != r[1]], [], [r[0] for r in t if r[0] == r[1]]
    if hv < max(1, len(h) * .5): return [], [], [' | '.join(r) for r in t]
    n = headers(t); d = t[n:]
    if re.match(r'(model|item)', t[0][0], re.I):
        r = [x for x in d if k in [key(y) for y in re.split(r'[/,]| or ', x[0])] or key(x[0]) == k]
        if not r and len(d) == 1: r = d
        if not r: return [], [], [' | '.join(x) for x in t]
        d = r[:1]; js = range(1, len(t[0]))
    else: js = range(len(t[0]))
    if len(d) > 1 and len({tuple(x) for x in d}) > 1: return [], [], [' | '.join(x) for x in t]
    o = []
    for j in js:
        p, v = path(t, n, j), d[0][j]
        if p and v and [p, v] not in o: o.append([p, v])
    return o, [], []
def feats(e):
    o = []
    for x in e.get('intro', []) + e.get('feats', []):
        x = re.sub(r'<a\b.*$', '', x).strip(' \u2027\u00b7*-/'); 
        if len(x) > 2 and x.lower() not in [y.lower() for y in o] and not re.match(r'(this product has been discontinued|replacement model|, welcome|note: for quality|notice\.)', x, re.I): o.append(x)
    return o
if __name__ == '__main__':
    O = {}; P = collections.Counter(); V = collections.defaultdict(collections.Counter); st = collections.Counter()
    for l in open(W + '/match.tsv', encoding='utf-8'):
        pid, slug, how = l.split('\t')[:3]
        if not slug: st['no page'] += 1; continue
        e = D[slug].get('en') or {}; z = D[slug].get('zh') or {}; o = dict(slug=slug, title=e.get('title', ''), feats=feats(e), rows=[], kit=[], other=[], zh=0)
        for t in e.get('tables') or []:
            r, k, x = take(t, slug); o['rows'] += [y for y in r if y not in o['rows']]; o['kit'] += [y for y in k if y[0] not in [q[0] for q in o['kit']]]; o['other'] += x
        O[pid] = o; st['rows'] += bool(o['rows']); st['kit'] += bool(o['kit']); st['other'] += bool(o['other']); st['nothing'] += not (o['rows'] or o['kit'] or o['other'])
        for p, v in o['rows']: P[p.lower()] += 1; V[p.lower()][v] += 1
    json.dump(O, open(W + '/makerspec.json', 'w'), ensure_ascii=False); print(dict(st), len(P))
    open(W + '/maker_paths.txt', 'w').write('\n'.join('%d\t%s\t%d vals: %s' % (n, p, len(V[p]), ' ;; '.join('%s' % v[:70] for v, c in V[p].most_common(6))) for p, n in P.most_common()))
    open(W + '/maker_other.txt', 'w').write('\n'.join(p + ' ' + o['slug'] + ' :: ' + ' ## '.join(o['other'])[:700] for p, o in O.items() if o['other']))
