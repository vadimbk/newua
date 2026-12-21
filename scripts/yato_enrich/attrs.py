#!/usr/bin/env python3
"""attrs.py <work dir>: toya.json + param_map.tsv + vals.py -> maker_attrs.json: code -> [[RU name, UK name, ru, uk]] and the open lists:
names_todo.tsv (maker names without a map row, by number of cards), words_todo.tsv (values without a translation). Rare names wait for "Дополнительные характеристики"."""
import collections, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import vals
W = sys.argv[1] if len(sys.argv) > 1 else "."; M = {}; UNIT = '|'.join(re.escape(a) for a in sorted(vals.UM, key=len, reverse=True))
for l in open(H + '/param_map.tsv', encoding='utf-8'):
    if l.strip() and l[0] != '#':
        a = l.rstrip('\n').split('\t'); assert len(a) == 4, l; M.setdefault(a[0], {})[a[1]] = (a[2], a[3])
def one(n, v):
    """-> (RU name, UK name, ru, uk, open words) | None (not for the buyer) | 'todo'"""
    if n not in M: return 'todo'
    v = v.replace('3.8"', '3/8"')
    if v.strip(' -') in ('', 'mm', 'm', 'kg') or re.fullmatch(r'-\s*\S+', v) and not re.search(r'\d', v): return None
    for u, t in M[n].items():
        if t[0] == '-': return None
        if u and v.endswith(u) and re.fullmatch(r'[\d.,\s~x/()"±<>≥≤;+\-]+', v[:-len(u)]) and not re.search(r'(?<![a-zA-Z])(%s)(?![a-zA-Z])' % UNIT, v[:-len(u)]):
            vals.AT[0] = t[0]; x = vals.conv(v[:-len(u)].strip()); return t[0], t[1], x[0], x[1], x[2]
    if '' not in M[n]: return 'todo'
    vals.AT[0] = M[n][''][0]; x = vals.conv(v); r, u = vals.agree(x[0], x[1], M[n][''][0]); return M[n][''][0], M[n][''][1], r, u, x[2]
if __name__ == '__main__':
    T = json.load(open(W + '/toya.json'))
    if os.path.exists(W + '/catalog.json'): T.update({c: o for c, o in json.load(open(W + '/catalog.json')).items() if c not in T})
    O = {}; todo = collections.Counter(); S = collections.defaultdict(collections.Counter); words = collections.Counter(); wn = {}
    for c, o in T.items():
        a = {}
        for n, v in o['rows']:
            if v == 'tak' and re.fullmatch(r'(?=.*[A-Z]{3})(?=.*[a-z])[A-Za-z0-9]+', n): r = ('Технологии', 'Технології', n, n, [])  # EASYclean, STRAINer ...
            elif n == 'Masa' and v.endswith('/m²'): r = one('Gramatura', v)
            else: r = one(n, v)
            if r is None: continue
            if r == 'todo': todo[n] += 1; S[n][v] += 1; continue
            r = (r[0], r[1]) + tuple(re.sub(r'\ba\.c\.', 'AC', re.sub(r'\bd\.c\.', 'DC', x)) for x in r[2:4]) + (r[4],)
            for w in set(r[4]): words[w] += 1; wn.setdefault(w, n)
            k = (r[0], r[1])
            if k in a: a[k] = [a[k][0] + ', ' + r[2], a[k][1] + ', ' + r[3]] if r[2] not in a[k][0] else a[k]
            else: a[k] = [r[2], r[3]]
        O[c] = [[k[0], k[1], v[0], v[1]] for k, v in a.items()]
    json.dump(O, open(W + '/maker_attrs.json', 'w'), ensure_ascii=False)
    open(W + '/names_todo.tsv', 'w').write('\n'.join('%s\t%d\t%s' % (n, c, ' ;; '.join(v[:60] for v, _ in S[n].most_common(4))) for n, c in todo.most_common()))
    open(W + '/words_todo.tsv', 'w').write('\n'.join('%s\t%s\t%d' % (w, wn[w], c) for w, c in words.most_common()))
    print(len(O), 'pages, attributes', sum(map(len, O.values())), 'names open', len(todo), 'on 3+ cards', sum(c > 2 for c in todo.values()), 'rows open', sum(todo.values()), 'words open', len(words))
