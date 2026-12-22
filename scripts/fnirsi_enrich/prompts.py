#!/usr/bin/env python3
"""prompts.py <work dir> [max bundle chars per prompt]: AI Studio prompt files, one LLM run per card group.
Group = cards of one maker model and variant (or one old model); its facts = maker sources of the first card + OUR CARD parts of every card.
Writes <dir>/ai/tr_in_NN.txt, <dir>/ai/groups.json {gid: [pids]}, <dir>/ai/batches.json {NN: [gids]}.
The answer (one ```json block) is read by read_ai.py."""
import collections, json, os, re, sys

W = sys.argv[1]; LIM = int(sys.argv[2]) if len(sys.argv) > 2 else 26000
B = json.load(open(W + '/bundles.json'))
cats = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1].split(',') for l in open(W + '/card_cats.tsv')}
byc = collections.defaultdict(list)
for l in open(W + '/attr_by_cat.tsv'):
    c, aid, ru, uk, n = l.rstrip('\n').split('\t'); byc[c].append((int(n), ru, uk))
os.makedirs(W + '/ai', exist_ok=True)
names = {l.split('\t')[0]: l.rstrip('\n').split('\t')[-1] for l in open(W + '/cards_ls.tsv')}

G = collections.OrderedDict()
for pid, b in B.items():
    key = (b['model'] + '|' + b['handle'] + '|' + b['variant']) if b['model'] != 'OLD' else 'OLD|' + pid
    G.setdefault(key, []).append(pid)
# old cards of one model share a group
OLD_SAME = [('7806791', '7805926'), ('902763', '904215')]
for a, b in OLD_SAME:
    G['OLD|' + a] += G.pop('OLD|' + b)
gids = {}; groups = {}
for n, (k, v) in enumerate(G.items(), 1):
    g = 'G%03d' % n; gids[k] = g; groups[g] = v
json.dump(groups, open(W + '/ai/groups.json', 'w'), indent=1)


def gtext(g):
    pids = groups[g]; first = open('%s/bundles/%s.txt' % (W, pids[0])).read()
    parts = re.split(r'(?m)^(?=### )', first)
    src = [p for p in parts if p.startswith('### SOURCE')]
    own = []
    for pid in pids:
        pp = re.split(r'(?m)^(?=### )', open('%s/bundles/%s.txt' % (W, pid)).read())
        own += [p for p in pp if p.startswith('### OUR CARD')]
        if pid != pids[0]: src += [p for p in pp if p.startswith('### SOURCE rcs')]
    return '=== GROUP %s: cards %s ===\n%s' % (g, ', '.join(pids), ''.join(own + src))


def dict_for(gs):
    c = collections.Counter(); uk = {}
    for g in gs:
        for pid in groups[g]:
            for k in cats.get(pid, []):
                for n, ru, u in sorted(byc.get(k, []), reverse=True)[:110]: c[ru] += n; uk[ru] = u
    return '\n'.join('%s | %s' % (ru, uk[ru]) for ru, n in c.most_common(170))


RULES = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules.txt')).read()
order = sorted(groups, key=lambda g: (min(cats.get(p, ['0'])[0] for p in groups[g]), g))
batches = {}; cur = []; size = 0
for g in order:
    t = len(gtext(g))
    if cur and (size + t > LIM or len(cur) >= 4):
        batches['%02d' % (len(batches) + 1)] = cur; cur = []; size = 0
    cur.append(g); size += t
if cur: batches['%02d' % (len(batches) + 1)] = cur
for nn, gs in batches.items():
    body = RULES.replace('{DICT}', dict_for(gs)).replace('{IDS}', ', '.join(gs))
    body += '\n\n' + '\n\n'.join(gtext(g) for g in gs)
    open('%s/ai/tr_in_%s.txt' % (W, nn), 'w').write(body)
json.dump(batches, open(W + '/ai/batches.json', 'w'), indent=1)
sz = [os.path.getsize('%s/ai/tr_in_%s.txt' % (W, n)) for n in batches]
print(len(groups), 'groups,', len(batches), 'prompts, size max', max(sz), 'total', sum(sz))
