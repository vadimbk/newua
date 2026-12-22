#!/usr/bin/env python3
"""text_jobs.py <work dir> <parts>: one block per model series (cards of one Bosch model with other kits share the text) ->
texts/series.json (G<n> -> pids) and texts/part<k>/in.txt for the text agents. A block holds the maker's words (bullets, summary paragraphs;
Russian page when there is one, else Ukrainian, else other language), up to 14 attributes, our old text (intro + features) and names."""
import json, os, re, sys, collections
W = sys.argv[1]; parts = int(sys.argv[2]); os.makedirs(W + '/texts', exist_ok=True)
F = json.load(open(W + '/facts.json')); D = json.load(open(W + '/before_ls_dump.json')); O = json.load(open(W + '/old.json')); A = json.load(open(W + '/attrs.json'))
def model(f, pid):
    for side in ('uk', 'ru'):
        o = f[side]
        if o and (o.get('group') or o.get('title')):
            t = re.sub(r'\(.*?\)', '', o.get('group') or o['title']); t = re.sub(r'^(PRO|EXPERT|Bosch)\s+', '', t.strip()); t = re.sub(r'\s+Professional$', '', t.strip())
            return re.split(r'\s+(з|с|в|у|із|со)\s+', t)[0].strip().lower()
    return 'pid' + pid
G = collections.defaultdict(list)
for pid, f in F.items(): G[model(f, pid)].append(pid)
series = {}; blocks = []
for i, (m, pids) in enumerate(sorted(G.items(), key=lambda x: x[1][0])):
    g = 'G%d' % (i + 1); series[g] = pids; f = F[pids[0]]
    src = f['ru'] or f['uk'] or (f['other'][0] if f['other'] else None)
    lang = 'RU' if f['ru'] else 'UK' if f['uk'] else (src.get('loc', 'OTHER') if src else '')
    b = ['### ' + g, 'NAMES: ' + ' || '.join(D[p]['name']['2'] for p in pids[:3]), 'CARDS: %d' % len(pids)]
    if src:
        b.append('MAKER_%s_TITLE: %s; category: %s' % (lang, src.get('title', ''), ' / '.join(src.get('category', [])[-2:])))
        if src.get('bullets'): b.append('MAKER_%s_BULLETS: %s' % (lang, ' | '.join(src['bullets'])))
        for s in src.get('summary', [])[:4]:
            b.append('MAKER_%s_TEXT: %s' % (lang, ' '.join([s[0], s[1]] + (s[2] if len(s) > 2 else [])).strip()[:900]))
        if src.get('functions'): b.append('MAKER_%s_FUNCTIONS: %s' % (lang, ' | '.join(src['functions'])[:900]))
        if f.get('sibling'): b.append('NOTE: maker data of the same model with another kit (%s)' % f['sibling'])
    at = [r for r in A.get(pids[0], []) if r[2]][:14]
    if at: b.append('ATTRS: ' + '; '.join('%s: %s' % (r[0], r[2]) for r in at))
    o = O[pids[0]]['2']
    if o['intro']: b.append('OLD: ' + ' '.join(o['intro'])[:700])
    if o['feats']: b.append('OLD_FEATURES: ' + ' | '.join(o['feats'])[:600])
    blocks.append('\n'.join(b))
json.dump(series, open(W + '/texts/series.json', 'w'), indent=0)
n = (len(blocks) + parts - 1) // parts
for k in range(parts):
    d = '%s/texts/part%d' % (W, k + 1); os.makedirs(d, exist_ok=True)
    open(d + '/in.txt', 'w').write('\n\n'.join(blocks[k * n:(k + 1) * n]) + '\n')
print(len(blocks), 'blocks in', parts, 'parts of', n)
