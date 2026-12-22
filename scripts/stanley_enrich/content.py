#!/usr/bin/env python3
"""content.py <work dir>: texts/part*/out.tsv + canon.tsv + name_tr.tsv + val_tr.tsv + photos_final.json -> content.json for stanley_enrich.php.
Names and values without a translation go to todo_names.tsv / todo_vals.tsv (nothing is guessed); with a todo left content.json is not written."""
import collections as C, glob, html, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); rd = lambda f: dict(l.rstrip('\n').split('\t')[:2] for l in open(f) if '\t' in l and l[0] != '#') if os.path.exists(f) else {}
SHOP = {}
for l in open(W + '/shop_attr_all.tsv'):   # every name the shop already has, the most used first
    x = l.rstrip('\n').split('\t')
    if len(x) == 4 and x[1].strip(): SHOP.setdefault(x[0].strip(), x[1].strip())
ALIAS = rd(H + '/alias.tsv'); NAME = {**rd(H + '/name_tr.tsv'), **SHOP, **rd(H + '/canon.tsv')}; VAL = rd(H + '/val_tr.tsv'); S = json.load(open(W + '/texts/series.json')); D = json.load(open(W + '/before_ls_dump.json'))
PH = json.load(open(W + '/photos_final.json')) if os.path.exists(W + '/photos_final.json') else {}
DROP = {tuple(l.rstrip('\n').split('\t')[:2]) for l in open(H + '/photo_drop.tsv') if l[0] != '#' and '\t' in l} if os.path.exists(H + '/photo_drop.tsv') else set()   # gallery photos of another product
FIX = {}
for l in open(H + '/attr_fix.tsv') if os.path.exists(H + '/attr_fix.tsv') else []:   # pid, RU name, new RU value ("" = drop the row)
    if l[0] == '#' or not l.strip(): continue
    x = l.rstrip('\n').split('\t'); FIX[(x[0], x[1])] = x[2] if len(x) > 2 else ''
T, A, K = {}, {}, {}
for f in sorted(glob.glob(W + '/texts/part*/out.tsv')):
    for l in open(f):
        r = l.rstrip('\n').split('\t')
        if r[0] == 'T': T[r[1]] = r[2:]
        elif r[0] == 'A': 
            q = {}
            for x in r[2:]:
                if '=' in x: n, v = x.split('=', 1); n = ALIAS.get(n.strip(), n.strip()); q.setdefault(n, v.strip())
            A[r[1]] = [[n, v] for n, v in q.items()]
        elif r[0] == 'K': K[r[1]] = (r[2].split(' | '), r[3].split(' | '))
for l in open(W + '/texts/fix_cut/fix.tsv') if os.path.exists(W + '/texts/fix_cut/fix.tsv') else []:   # kits and parameters that the cut old texts had lost
    r = l.rstrip('\n').split('\t')
    if r[0] == 'K': K[r[1]] = (r[2].split(' | '), r[3].split(' | '))
    elif r[0] == 'A':
        for x in r[2:]:
            if '=' in x:
                n, v = x.split('=', 1); n = ALIAS.get(n.strip(), n.strip()); h = [y for y in A[r[1]] if y[0] == n]
                if h: h[0][1] = v.strip()
                else: A[r[1]].append([n, v.strip()])
for (p, n), v in FIX.items():
    if v and p in A and n not in [x[0].strip() for x in A[p]]: A[p].append([n, v])
cap = lambda s: s[:1].upper() + s[1:]
HOLD = set(open(W + '/hold.txt').read().split()) if os.path.exists(W + '/hold.txt') else set()   # cards not written yet
esc = lambda s: html.escape(s.strip(), quote=False)
def desc(t, kit, l):
    h = (('Особенности', 'Назначение', 'Комплектация'), ('Особливості', 'Призначення', 'Комплектація'))[l]; r1, r2, f, p = t[l * 4:l * 4 + 4]; o = '<p>%s</p>' % esc(r1)
    if r2.strip() not in ('', '-'): o += '\n<p>%s</p>' % esc(r2)
    o += '\n<h2>%s</h2>\n<ul>\n%s\n</ul>' % (h[0], '\n'.join('<li>%s</li>' % esc(cap(x.strip())) for x in f.split(' | ')))
    if p.strip() not in ('', '-'): o += '\n<h2>%s</h2>\n<p>%s</p>' % (h[1], esc(p))
    if kit: o += '\n<h2>%s</h2>\n<ul>\n%s\n</ul>' % (h[2], '\n'.join('<li>%s</li>' % esc(cap(x.strip())) for x in kit))
    return o
neutral = lambda v: not re.search('[а-яёА-ЯЁ]', v)
tn, tv = C.Counter(), C.Counter(); out = {}; cnt = C.Counter(n for a in A.values() for n, _ in a); used = {l.split('\t')[0].strip() for l in open(W + '/shop_attr_all.tsv')}
for g, ps in S.items():
    for p in ps:
        if g not in T or p not in A: tn['!! no text ' + p] += 1; continue
        at = []
        for n, v in A[p]:
            n = n.strip(); v = FIX.get((p, n), v).strip()
            if not v: continue
            uk = v if neutral(v) else VAL.get(v)
            if n not in NAME: tn[n] += 1
            if uk is None: tv[v] += 1
            at.append([n, NAME.get(n), v, uk] + (['ext'] if cnt[n] < 3 and n not in used else []))
        k = K.get(p, ([], [])); ph = PH.get(p, {'main': '', 'extra': []}); out[p] = {'desc': {'2': desc(T[g], k[0], 0), '3': desc(T[g], k[1], 1)}, 'attrs': at, 'del': [[n, NAME[n]] for (q, n), v in FIX.items() if q == p and not v and n in NAME], 'main': ph['main'], 'extra': [x for x in ph['extra'] if (p, x) not in DROP]}
open(W + '/todo_names.tsv', 'w').write(''.join('%s\t%d\n' % x for x in tn.most_common())); open(W + '/todo_vals.tsv', 'w').write(''.join('%s\t%d\n' % x for x in tv.most_common()))
print(len(out), 'cards of', len(D), '; names to translate', len(tn), '; values', len(tv), '; attributes per card', round(sum(len(c['attrs']) for c in out.values()) / max(1, len(out)), 1), '; kits', len(K))
out = {p: v for p, v in out.items() if p not in HOLD}; print('held back', len(HOLD), 'to write', len(out))
if not tn and not tv: json.dump(out, open(W + '/content.json', 'w'), ensure_ascii=False); print('content.json written')
