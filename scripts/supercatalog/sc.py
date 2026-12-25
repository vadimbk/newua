#!/usr/bin/env python3
"""sc.py match <dir> <brand code>   shop.json -> links.tsv (sure pairs) + review.tsv (a person decides)
sc.py pull <dir>                 links.tsv -> cards.json (uk, ru, en, de) + lang.tsv (what has to be translated)
sc.py changes <dir>              links.tsv against the live versions -> changed.txt
sc.py new <dir> <brand code> [after id]   products of the brand added after that id -> new.tsv, prints the id for the next time
sc.py glossary <dir>             checked terms -> glossary.tsv (term, kind, uk, ru)"""
import collections, json, sys, urllib.request
ENV = '/var/www/ls.radio-shop.com.ua/.env'; API = 'http://10.100.0.108:8080/v1/'
KEY = next(l.split('=', 1)[1].strip().strip('"\'') for l in open(ENV) if l.startswith('TOOLBASE_API_KEY='))
def call(path, data=None):
    q = urllib.request.Request(API + path, None if data is None else json.dumps(data).encode(), {'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(q, timeout=90))   # any error stops the run, nothing is guessed
def parts(x, n): return [x[i:i + n] for i in range(0, len(x), n)]
def links(d): return [l.rstrip('\n').split('\t') for l in open(d + '/links.tsv')]
cmd, d = sys.argv[1:3]
if cmd == 'match':
    shop = json.load(open(d + '/shop.json')); ask = []; sure = []; review = []
    for c in shop:
        i = {k: v for k, v in {'brand': sys.argv[3], 'ean': c['isbn'], 'article': c['mpn'], 'model': c['mpn']}.items() if v}
        if len(i) > 1: ask.append((c, i))
        else: review.append((c, 'no mpn and no EAN', []))
    res = [r for p in parts(ask, 500) for r in call('match', {'items': [i for _, i in p]})['results']]
    for (c, i), r in zip(ask, res):
        k = r['candidates']; by = k[0]['matched_by'] if k else []
        code = any(x.startswith(('article', 'model')) for x in by)
        if not k: review.append((c, 'not in the catalogue', k))
        elif len(k) > 1: review.append((c, 'several candidates', k))
        elif 'article' in i and not code: review.append((c, 'EAN fits, article differs', k))
        else: sure.append((c, k[0]))
    n = collections.Counter(k['id'] for _, k in sure)
    review += [(c, 'one product on several cards', [k]) for c, k in sure if n[k['id']] > 1]
    sure = [(c, k) for c, k in sure if n[k['id']] == 1]
    with open(d + '/links.tsv', 'w') as f:
        for c, k in sure: print(c['product_id'], k['id'], '', k['article'] or '', c['name'], sep='\t', file=f)
    with open(d + '/review.tsv', 'w') as f:
        for c, why, k in review: print(c['product_id'], c['quantity'], why, c['mpn'], c['name'], '; '.join('%s %s' % (x['id'], x['article']) for x in k), sep='\t', file=f)
    print('cards', len(shop), 'sure', len(sure), 'review', dict(collections.Counter(w for _, w, _ in review)))
elif cmd == 'pull':
    L = links(d); C = {}; gone = []
    for p in parts([int(x[1]) for x in L], 100):
        r = call('products', {'ids': p, 'langs': ['uk', 'ru', 'en', 'de']}); C.update((x['id'], x) for x in r['products']); gone += r['missing']
    json.dump(C, open(d + '/cards.json', 'w'), ensure_ascii=False, indent=1)
    with open(d + '/links.tsv', 'w') as f:
        for x in L: x[2] = C[int(x[1])]['version'] if int(x[1]) in C else x[2]; print(*x, sep='\t', file=f)
    n = collections.Counter()
    with open(d + '/lang.tsv', 'w') as f:
        for x in L:
            t = C.get(int(x[1]), {}).get('texts', {})
            for field in ('description', 'params'):
                src = next((l for l in ('en', 'de', 'uk', 'ru') if t.get(l, {}).get(field)), None)
                for l in ('uk', 'ru'):
                    s = 'official' if t.get(l, {}).get(field) and not t[l]['translated_from'] else 'translated' if t.get(l, {}).get(field) else 'from ' + src if src else 'no source'
                    n[field, l, s] += 1; print(x[0], x[1], field, l, s, sep='\t', file=f)
    print('cards', len(C), 'missing', gone); [print(*k, v) for k, v in sorted(n.items())]
elif cmd == 'changes':
    L = links(d); V = {}; gone = []
    for p in parts([int(x[1]) for x in L], 500): r = call('versions', {'ids': p}); V.update(r['versions']); gone += r['missing']
    ch = [x for x in L if x[1] in V and V[x[1]] != x[2]]
    open(d + '/changed.txt', 'w').write(''.join('%s\t%s\n' % (x[0], x[1]) for x in ch)); print('linked', len(L), 'changed', len(ch), 'missing', gone)
elif cmd == 'new':
    after = int(sys.argv[4]) if len(sys.argv) > 4 else 0; page = after; P = []
    while page is not None: r = call('brands/%s/products?after=%d' % (sys.argv[3], page)); P += r['products']; page = r['next']
    with open(d + '/new.tsv', 'w') as f:
        for p in P: print(p['id'], p['article'] or '', p['kind'] or '', p['created'], p['name'] or '', sep='\t', file=f)
    print('new', len(P), 'next time after', max([p['id'] for p in P] + [after]))
elif cmd == 'glossary':
    T = call('glossary')['terms']
    with open(d + '/glossary.tsv', 'w') as f:
        for x in T: print(x['term'], x['kind'], x['texts'].get('uk', ''), x['texts'].get('ru', ''), sep='\t', file=f)
    print('terms', len(T))
