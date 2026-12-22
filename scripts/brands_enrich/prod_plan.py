#!/usr/bin/env python3
"""prod_plan.py <work dir>: ls_now.json + prod_0.json (yato_enrich/prod_state.php) + compare.json (prod_compare.py) -> plan.json for
yato_enrich/prod_apply.php, files.txt (photos new on prod) and files_differ.txt (same path, other content on ls: cleaned photos).
Copy of yato_enrich/prod_plan.py for the Tcom (EMT-) cards: description only (names and meta stay as on prod); a field that ls left
as it was but prod changed (compare.json ls_same_prod_differs) keeps the prod value. Prices, stock, URLs, categories, codes: never."""
import collections, filecmp, html, json, os, re, sys
W = sys.argv[1]; L = json.load(open(W + '/ls_now.json')); R = json.load(open(W + '/prod_0.json')); CMP = json.load(open(W + '/compare.json'))
SRC, DST = '/var/www/ls.radio-shop.com.ua/html/image/', '/var/www/radio-shop.com.ua/html/image/'
K = lambda s: re.sub(r'[\s,.:;\'"`()/-]+', '', html.unescape(s or '').lower()); pair = lambda n: K(n.get('2')) + '|' + K(n.get('3'))
idx = {}   # name pair -> ids on prod, the most used first
for i, n in R['names'].items(): idx.setdefault(pair(n), []).append(i)
for k in idx: idx[k].sort(key=lambda i: -R['used'].get(i, 0))
mp = {}; new = {}; st = collections.Counter(); P = {}; files = {}; warn = []
for p, a in L['cards'].items():
    b = R['cards'][p]; b['attrs'] = b['attrs'] or {}; a['attrs'] = a['attrs'] or {}; at = {}
    for i, x in a['attrs'].items():
        if i not in mp:
            n = L['names'][i]; k = pair(n)
            if i in R['names'] and pair(R['names'][i]) == k: mp[i] = i
            elif k in idx: mp[i] = next((j for j in idx[k] if R['group'][j] == L['group'][i]), idx[k][0]); st['other id on prod'] += 1; st['other group on prod'] += R['group'][mp[i]] != L['group'][i]
            else: mp[i] = 'new' + i; new['new' + i] = [n['2'], n['3'], L['group'][i]]
        if set(x) != {'2', '3'} or not x['2'].strip() or not x['3'].strip(): warn.append((p, 'one language', L['names'][i]['2'], x)); continue
        if mp[i] in at:
            if K(at[mp[i]]['2']) != K(x['2']): warn.append((p, 'two attributes became one', L['names'][i]['2'], at[mp[i]]['2'], x['2'], a['text']['2']['name'][:50]))
            else: st['the same row twice on ls'] += 1
            continue
        at[mp[i]] = x
    cm = CMP.get(p, {})
    tx = {l: dict(b['text'][l], description=(b if cm.get('desc' + l) == 'ls_same_prod_differs' else a)['text'][l]['description']) for l in '23'}
    if cm.get('attrs') == 'ls_same_prod_differs':
        at = b['attrs']
    if cm.get('photos') == 'ls_same_prod_differs':
        a = dict(a, image=b['image'], images=b['images'])
    im = [i[1] for i in a['images']]; old = [i[1] for i in b['images']]
    for i in [a['image']] + im:
        f = html.unescape(i)
        if not f: continue
        if not os.path.isfile(SRC + f):
            if not os.path.isfile(DST + f): warn.append((p, 'no file on both', f))
        elif not os.path.isfile(DST + f): files[f] = 'new'
        elif f not in files and not filecmp.cmp(SRC + f, DST + f, shallow=True): files[f] = 'differs'
    ch = {'text': {l: {f: v for f, v in tx[l].items() if v != b['text'][l][f]} for l in '23'}, 'image': a['image'] if a['image'] != b['image'] else None, 'images': a['images'] if im != old else None, 'attrs': at if at != b['attrs'] else None}
    for l in '23':
        for f in ch['text'][l]: st[f] += 1
        if 'ls.radio-shop' in tx[l]['description']: warn.append((p, 'staging host in the text'))
        if not tx[l]['description'].strip(): warn.append((p, l, 'empty text'))
    st['main photo'] += ch['image'] is not None; st['gallery'] += ch['images'] is not None; st['attrs'] += ch['attrs'] is not None
    if ch['text']['2'] or ch['text']['3'] or any(ch[k] is not None for k in ('image', 'images', 'attrs')): P[p] = {'before': {k: b[k] for k in ('text', 'image', 'images', 'attrs')}, 'set': ch}
json.dump({'db': R['db'], 'new': new, 'cards': P}, open(W + '/plan.json', 'w'), ensure_ascii=False); open(W + '/files.txt', 'w').write(''.join(f + '\n' for f in sorted(files) if files[f] == 'new')); open(W + '/files_differ.txt', 'w').write(''.join(f + '\n' for f in sorted(files) if files[f] == 'differs'))
print(len(P), 'cards', dict(st)); print('attributes in use', len(mp), 'to create', len(new)); print('files', collections.Counter(files.values()), 'MB', sum(os.path.getsize(SRC + f) for f, k in files.items() if k == 'new') // 2**20); print('differs:', [f for f, k in files.items() if k == 'differs'][:8])
print('remarks', len(warn), collections.Counter(w[1] for w in warn)); print(*warn[:12], sep='\n'); print([v[:2] for v in new.values() if len(v[0]) > 64 or len(v[1]) > 64][:5], collections.Counter(v[2] for v in new.values()))
