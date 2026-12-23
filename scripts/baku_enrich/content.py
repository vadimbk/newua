#!/usr/bin/env python3
"""content.py <work dir>: batch_*/answers.json + fixes.json (hand fixes, pid -> {field: value}) -> script checks -> content.json for baku_enrich.php.
Prints totals; the findings go to check.tsv (pid, kind, detail). Nothing is written to a site."""
import collections, glob, html, json, os, re, sys
W = sys.argv[1].rstrip('/') + '/'; L = lambda f: json.load(open(W + f)) if os.path.exists(W + f) else {}
J, D, AT, PH = L('jobs.json'), L('dump_ls_0.json'), L('attrs_ls_0.json')['cards'] or {}, L('photos_final.json'); A = {}
for f in sorted(glob.glob(W + 'batch_*/answers.json')): A.update(json.load(open(f)))
for p, x in L('fixes.json').items():   # "rows": {RU name: [ru, uk] | null (row removed) | [RU name, UK name, ru, uk] (new or renamed row)}
    if p not in A: continue
    for k, v in x.pop('rows', {}).items():
        for g in ('attrs', 'ext'):
            i = [n for n, r in enumerate(A[p][g]) if r[0] == k]
            for n in reversed(i):
                if v is None: del A[p][g][n]
                elif len(v) == 4: A[p][g][n] = list(v)
                else: A[p][g][n][2:] = v
        if v is not None and len(v) == 4 and list(v) not in A[p]['attrs'] + A[p]['ext']: A[p]['attrs'].append(list(v))
        if v is not None and len(v) == 2 and not any(r[0] == k for r in A[p]['attrs'] + A[p]['ext']): sys.exit('%s: no row %s' % (p, k))
    A[p].update(x)
norm = lambda x: '%g' % float(x.replace(',', '.'))
num = lambda s: {norm(x) for x in re.findall(r'\d+(?:[.,]\d+)?', s)}
flat = lambda v: ' '.join(map(flat, v)) if isinstance(v, (list, tuple)) else ' '.join(map(flat, v.values())) if isinstance(v, dict) else str(v)
H = {2: ('Назначение', 'Дополнительные функции', 'Комплектация'), 3: ('Призначення', 'Додаткові функції', 'Комплектація')}
BAN = re.compile(r'наявн|повинн|masterclub|купит|оптом|доставк|гаранти|гаранті|[\u00ab\u00bb\u201c-\u201f\u2013\u2014]|\bMOQ\b', re.I); C, T = {}, []
NM = dict((x[0], x[1:]) for x in (l.rstrip('\n').split('\t') for l in open(os.path.dirname(os.path.abspath(__file__)) + '/names.tsv')))   # one parameter = one name
bare = lambda s: re.sub(r'[\W_]+', ' ', s.lower()).strip()   # the shop's own spelling of an attribute name wins (quotes, punctuation)
add = lambda p, k, d: T.append((p, k, str(d)))
esc = lambda s: html.escape(html.unescape(s), quote=False)
for p, j in J.items():
    a = A.get(p)
    if not a: add(p, 'no answer', ''); continue
    own = {bare(r[1]): (r[1], r[2]) for r in AT.get(p, [])}
    for r in a['attrs'] + a['ext']: r[:2] = NM.get(r[0], r[:2]); r[:2] = own.get(bare(r[0]), r[:2])
    for g in ('attrs', 'ext'):   # the purpose is a text section, never an attribute
        for r in [r for r in a[g] if r[0] == 'Назначение']:
            a[g].remove(r)
            if not a['purpose_ru']: a['purpose_ru'], a['purpose_uk'] = r[2], r[3]
        for r in a[g]:
            if r[0] == 'Тип': r[2:] = [x[:1].upper() + x[1:] for x in r[2:]]
    for k in ('text_ru', 'text_uk'): a[k] = a[k].replace('Micro&amp;Nano', 'Micro/Nano')
    rows = a['attrs'] + a['ext']; new = flat([rows, a['kit_ru'], a['kit_uk'], a['purpose_ru'], a['purpose_uk'], a['func_ru'], a['func_uk'], a['text_ru'], a['text_uk']])
    old = flat([j['text_ru'], j['text_uk'], [r[3:] for r in j['cur_attrs']]]); src = flat([j['name'], old, j.get('maker', ''), j.get('supplier', ''), j.get('dealers', '')])
    if num(new) - num(src): add(p, 'new number', sorted(num(new) - num(src)))
    if num(old) - num(new) - num(flat(j['name'])): add(p, 'lost number', sorted(num(old) - num(new) - num(flat(j['name']))))
    for l in ('ru', 'uk'):
        t = flat([a['text_' + l], a['purpose_' + l], a['func_' + l], a['kit_' + l], [(bare(r[0 if l == 'ru' else 1]), r[2 if l == 'ru' else 3]) for r in rows]])
        if BAN.search(t): add(p, 'banned ' + l, sorted(set(BAN.findall(t))))
        if re.search('[іїєґ]' if l == 'ru' else '[ыэъё]', t, re.I): add(p, 'language ' + l, re.findall(r'\S*[іїєґ]\S*' if l == 'ru' else r'\S*[ыэъё]\S*', t, flags=re.I)[:5])
        if re.sub(r'</?p>', '', a['text_' + l]).count('<'): add(p, 'html ' + l, a['text_' + l][:80])
        if not a['text_' + l].startswith('<p>'): add(p, 'no text ' + l, a['text_' + l][:60])
        n = len(re.findall(r'\w+', re.sub('<[^>]+>', ' ', a['text_' + l])))
        if n < 15 or n > 190: add(p, 'length ' + l, n)
    for f in ('kit', 'func'):
        if len(a[f + '_ru']) != len(a[f + '_uk']): add(p, f + ' RU/UK', (len(a[f + '_ru']), len(a[f + '_uk'])))
        if num(flat(a[f + '_ru'])) != num(flat(a[f + '_uk'])): add(p, f + ' numbers RU/UK', '')
    if num(a['text_ru'] + a['purpose_ru']) != num(a['text_uk'] + a['purpose_uk']): add(p, 'text numbers RU/UK', '')
    seen = collections.Counter(r[0].lower() for r in rows)
    for r in rows:
        if len(r) != 4 or not all(isinstance(x, str) and x.strip() for x in r): add(p, 'bad row', r)
        elif max(map(len, r[:2])) > 64: add(p, 'long name', r[0])
        elif num(r[2]) != num(r[3]): add(p, 'row numbers RU/UK', r)
        elif seen[r[0].lower()] > 1: add(p, 'double row', r[:3])
        elif re.search(r'комплектац|назначение|гаранти', r[0], re.I): add(p, 'row belongs to text', r[0])
    if len(rows) < 2: add(p, 'few attributes', len(rows))
    for c in a.get('conflicts', []): add(p, 'conflict', c)
    d = {}
    for l, k in ((2, 'ru'), (3, 'uk')):
        o = a['text_' + k]; h = H[l]
        if a['purpose_' + k]: o += '\n<h2>%s</h2>\n<p>%s</p>' % (h[0], esc(a['purpose_' + k]))
        for f, t in (('func', h[1]), ('kit', h[2])):
            if a[f + '_' + k]: o += '\n<h2>%s</h2>\n<ul>%s</ul>' % (t, ''.join('<li>%s</li>' % esc(x) for x in a[f + '_' + k]))
        d[l] = o
    keep = {(r[0], r[1]) for r in rows}
    C[p] = {'desc': d, 'attrs': a['attrs'] + [r + ['ext'] for r in a['ext']], 'del': [[r[1], r[2]] for r in AT.get(p, []) if (r[1], r[2]) not in keep], **PH.get(p, {'main': '', 'extra': []})}
json.dump(C, open(W + 'content.json', 'w'), ensure_ascii=False, indent=0)
open(W + 'check.tsv', 'w').write('\n'.join('\t'.join(t) for t in T))
print(len(C), 'cards', sum(len(c['attrs']) for c in C.values()), 'attribute rows |', dict(collections.Counter(t[1] for t in T)))
