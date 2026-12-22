#!/usr/bin/env python3
"""tr_build.py <work dir>: strings that exist in one language only -> tr/items.tsv (id, from, text) and the AI Studio prompts tr/tr_in_pN.txt.
  N<n> spec names, V<n> spec values (attrs_todo.tsv); K<n> kit items of cards whose kit is on one page language only;
  O<n> names, values and kit items of cards known only from pl/de/en pages. Pairs already seen on aligned pages are not asked."""
import json, os, re, sys, collections
W = sys.argv[1]; os.makedirs(W + '/tr', exist_ok=True)
F = json.load(open(W + '/facts.json')); P = json.load(open(W + '/pairs.json'))
known = {k[4:] for k in P['values'] if k.startswith('KIT:')} | {r[0][4:] for v in P['values'].values() for r in v if r[0].startswith('KIT:')}
items = collections.OrderedDict()
def add(kind, frm, text):
    text = re.sub(r'\s+', ' ', text).strip()
    if text and (kind, frm, text) not in items: items[(kind, frm, text)] = None
for l in open(W + '/attrs_todo.tsv'):
    kind, d, n, s = l.rstrip('\n').split('\t'); add('N' if kind == 'name' else 'V', 'uk' if d == 'uk->ru' else 'ru', s)
for f in F.values():
    U, R = f['uk'], f['ru']; ku = U['kit'] if U else []; kr = R['kit'] if R else []
    if ku and not (kr and len(kr) == len(ku)):
        for x in ku:
            if x not in known: add('K', 'uk', x)
    elif kr and not ku:
        for x in kr:
            if x not in known: add('K', 'ru', x)
    if not U and not R and f['other']:
        o = f['other'][0]; lang = o.get('loc', '')[-5:].split('_')[-1].split('-')[0]
        lang = {'pl': 'pl', 'de': 'de', 'en': 'en', 'pt': 'pt'}.get(lang[-2:], lang[-2:])
        for sec, n, v in o['specs']: add('O', lang, n); add('O', lang, v) if re.search(r'[^\d\s,.\-/x°%]', v) else None
        for x in o['kit']: add('O', lang, x)
ids = {}
with open(W + '/tr/items.tsv', 'w') as out:
    for i, (kind, frm, text) in enumerate(items):
        k = '%s%d' % (kind, i + 1); ids[k] = (kind, frm, text); out.write('%s\t%s\t%s\n' % (k, frm, text))
RULES = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tr_rules.txt'), encoding='utf-8').read()
keys = list(ids); part = 250
for p in range(0, len(keys), part):
    with open('%s/tr/tr_in_p%d.txt' % (W, p // part + 1), 'w') as o:
        o.write(RULES + '\n```tsv\n' + ''.join('%s\t%s\t%s\n' % (k, ids[k][1], ids[k][2]) for k in keys[p:p + part]) + '```\n')
print(len(keys), 'strings,', collections.Counter(k[0] for k in keys), (len(keys) + part - 1) // part, 'prompts')
