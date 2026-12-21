#!/usr/bin/env python3
"""text_prompts.py <work dir> [cards per file]: cards with a short text (below 450 characters without specs and kit) -> txt/tr_in_NNN.txt, txt/list.json.
Prompts already answered are not built again. Every prompt holds all facts of its cards."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
T = json.load(open(W + '/textspec.json')); A = json.load(open(W + '/cards_ls_0.json')); M = json.load(open(W + '/makerspec.json')); F = json.load(open(W + '/final_attrs.json'))
USE = ('text', 'p', 'li', 'li:other', 'li:top', 'li:spec', 'row'); LIM = 450
rest = lambda p: [(a, b) for k, a, b in T[p]['rest'] if k in USE]
S = [p for p in T if sum(len(a) for a, b in rest(p)) < LIM]
SKIP = {'1339', '1592', '1714', '1573', '3824', '1519', '1600', '1963', '2421', '1384'}
def block(p):
    n = A[p]['name']['2'].replace('&#039;', "'").replace('&amp;', '&').replace('&quot;', '"'); m = M.get(p) or {}
    x = '### %s\nNAME: %s' % (p, n) + '\nNAME UK: ' + A[p]['name'].get('3', '').replace('&#039;', "'").replace('&quot;', '"')
    if m: x += '\nMAKER: ' + (m['title'].replace('\n', ' ') + '. ' + ' / '.join(f for f in m['feats'] if not re.match(r'(what (is|are)|which|how|who|do|can|does|unit: ?mm|optional replacement|individual packing)\b', f, re.I)))[:900]
    o = ' / '.join(a for a, b in rest(p))
    if o: x += '\nOLD TEXT: ' + o
    at = '; '.join('%s: %s' % (r[1], r[3][:160]) for r in F.get(p, []) if r[0] not in SKIP)[:420]
    kit = next((r[3] for r in F.get(p, []) if r[0] == '3824'), '')
    if at: x += '\nTABLE (for understanding): ' + at
    if kit: x += '\nKIT (stands in the table): ' + kit[:350]
    return x
os.makedirs(W + '/txt', exist_ok=True); lf = W + '/txt/list.json'; done = json.load(open(lf)) if os.path.exists(lf) else {}
used = {p for v in done.values() for p in v}; todo = [p for p in S if p not in used]; k = len(done)
if '--test' in sys.argv: todo = todo[::max(1, len(todo) // N)][:N]
R = open(H + '/text_rules.txt', encoding='utf-8').read()
for i in range(0, len(todo), N):
    k += 1; L = todo[i:i + N]; done['%03d' % k] = L; open(W + '/txt/tr_in_%03d.txt' % k, 'w', encoding='utf-8').write(R + '\n\n'.join(map(block, L)) + '\n')
json.dump(done, open(lf, 'w')); print(len(S), 'short,', len(todo), 'cards in', k, 'files')
