#!/usr/bin/env python3
"""new_read.py <work dir>: new_facts.json + virok_now.json (dump.php of ls) -> groups.json (code -> group) and read_<group>.txt for the
writing agents: facts of every code (feed and site, site texts only when they say more than the name) and SIBLINGS (shop VIROK cards of
the same code prefix: name, attributes, first paragraph) as models of style and attribute names."""
import collections, html, json, re, sys
W = sys.argv[1]; F = json.load(open(W + '/new_facts.json')); NOW = json.load(open(W + '/virok_now.json'))
CAT = {}
for l in open(W + '/catattr.tsv', encoding='utf-8'): pass
GROUP = {'finish': {305, 307, 303, 383}, 'hand': {349, 351, 352, 350, 221, 358, 432, 376, 310, 301}, 'home': {331, 429, 99},
         'safety': {402, 403, 476, 142, 145, 166, 532, 105}, 'trim': {390}}
def grp(o):
    if o['feed']['name'].startswith('Щітки вугільні'): return 'trim'
    if o['category_id'] == 374: return 'home'
    return next(g for g, s in GROUP.items() if o['category_id'] in s)
un = lambda s: html.unescape(html.unescape(s or ''))
plain = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', un(h))).strip()
SIB = collections.defaultdict(list)
for p, c in NOW.items():
    k = re.sub(r'^1?V-', '', c['upc'].strip())
    if c['status'] != '1' or not c['desc'].get('2'): continue
    at = collections.defaultdict(dict)
    for aid, l, n, t in c['attrs']: at[aid][str(l)] = (un(n), un(t))
    a = '; '.join('%s: %s' % v['2'] for v in at.values() if '2' in v)
    first = plain(c['desc']['2'])[:350]
    SIB[k[:3]].append((k, un(c['name']['2']), a, first))
GR = {k: grp(o) for k, o in F.items()}; json.dump(GR, open(W + '/groups.json', 'w'), ensure_ascii=False, indent=0)
CN = {}
for l in open(W + '/../../scripts/virok_enrich/new_category.tsv', encoding='utf-8'):
    if l.strip() and l[0] != '#': x = l.rstrip('\n').split('\t'); CN[int(x[1])] = x[2]
for g in GROUP:
    ks = sorted(k for k, v in GR.items() if v == g); out = ['# group %s: %d codes; rules scripts/virok_enrich/new_rules.md' % (g, len(ks)), '']
    sib = []; seen = set()
    for k in ks:
        for s in sorted(SIB.get(k[:3], []), key=lambda s: s[0])[:3]:
            if s[0] not in seen and len(sib) < 45: seen.add(s[0]); sib.append(s)
    out.append('## SIBLINGS (cards of the shop, models of style and attribute names; their numbers are not your facts)')
    for s in sib: out += ['- %s | %s' % (s[0], s[1]), '  attrs: ' + s[2], '  text: ' + s[3]]
    out += ['', '## CODES']
    for k in ks:
        o = F[k]; f = o['feed']
        out.append('== %s | category %d (%s)' % (k, o['category_id'], CN.get(o['category_id'], '')))
        out.append('feed name: ' + f['name'])
        if f['text'] and len(f['text']) > 20: out.append('feed text: ' + f['text'].replace('\n', ' / '))
        for l in ('ru', 'ua'):
            s = o.get(l)
            if not s: continue
            out.append('site %s name: %s%s' % (l, s['name'], ' | maker: ' + s['maker'] if s['maker'] and l == 'ru' else ''))
            if s['text'] and s['text'].strip(' .') != s['name'].strip(' .'): out.append('site %s text: %s' % (l, s['text'].replace('\n', ' / ')))
        out.append('')
    open('%s/read_%s.txt' % (W, g), 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print(g, len(ks), 'codes', len(sib), 'siblings')
