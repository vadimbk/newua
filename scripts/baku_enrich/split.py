#!/usr/bin/env python3
"""split.py <work dir> <n> [first batch number] [not:|only:<list.json>]: jobs.json -> batch_<k>/jobs.json (neighbours in name order stay together, equal size) + attr_names.txt; cat_names is folded there."""
import collections, json, os, sys
W, n = sys.argv[1], int(sys.argv[2]); J = json.load(open(W + '/jobs.json'))
k0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1
if len(sys.argv) > 4: m, f = sys.argv[4].split(':'); X = set(json.load(open(W + '/' + f))); J = {p: j for p, j in J.items() if (p in X) == (m == 'only')}
S = lambda v: len(json.dumps(v, ensure_ascii=False))
names = {p: j.pop('cat_names') for p, j in J.items()}
ks = sorted(J, key=lambda p: J[p]['name']['2'].lower().replace('ё', 'е')); tot = sum(S(J[p]) for p in ks); B = [[] for _ in range(n)]; a = 0
for p in ks: B[min(n - 1, a * n // tot)].append(p); a += S(J[p])
for i, b in enumerate(B, k0):
    d = '%s/batch_%d' % (W, i); os.makedirs(d, exist_ok=True)
    json.dump({p: J[p] for p in b}, open(d + '/jobs.json', 'w'), ensure_ascii=False, indent=0)
    c = collections.Counter(tuple(x) for p in b for x in names[p])
    open(d + '/attr_names.txt', 'w').write('\n'.join('\t'.join(x) for x, _ in c.most_common(110)))
    print(i, len(b), 'cards', os.path.getsize(d + '/jobs.json') // 1024, 'KB', J[b[0]]['name']['2'][:30], '..', J[b[-1]]['name']['2'][:30])
