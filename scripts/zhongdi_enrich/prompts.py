#!/usr/bin/env python3
"""prompts.py <work dir> [--test N]: one LLM run for the whole card (attributes + texts RU, UK). facts.json -> gen/tr_in_NNN.txt and gen/list.json (NNN -> pids).
A card that already stands in a prompt is never built again. Batches are cut by size (about 30k characters of facts, at most 12 cards), one series together."""
import json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); F = json.load(open(W + '/facts.json')); R = open(H + '/rules.txt', encoding='utf-8').read()
sq = lambda s, n: re.sub(r'\s*\n\s*', ' / ', re.sub(r'[ \t]+', ' ', s)).strip()[:n]
def block(p):
    o = F[p]; x = ['### %s' % p, 'NAME: ' + o['name'], 'NAME UK: ' + o['name_uk']]
    if o.get('maker'): x.append('SITE (%s%s): %s' % (o['site'], ', similar model' if o['how'] == 'base' else '', sq(o['maker'], 2300)))
    sp = []
    for m, h, r in o.get('spare', []):
        t = '%s: %s - %s' % (m, h, r)
        if t not in sp: sp.append(t)
    if sp: x.append('SPARE: ' + sq(' // '.join(sp), 1200))
    for n, b, im, f in [a for a in o.get('arch', []) if a[1].strip()][:2]: x.append('OLD SITE (%s): %s' % (n.split('_')[0], sq(b, 900)))
    old = sq(o['old'], 2200); seen = re.sub(r'\W+', '', old.lower())
    for k, n in (('wst', 1), ('tcom', 0), ('rcs', 0)):
        a = o.get(k)
        if not a: continue
        t, b = a[n], a[n + 1]; b = re.sub(r'(?s)(\u0422\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0438\u0435 \u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0438\s*)?\u041d\u0430\u043f\u0438\u0441\u0430\u0442\u044c \u043e\u0442\u0437\u044b\u0432.*', '', b)
        b = ' / '.join(l for l in b.split('\n') if len(re.sub(r'\W+', '', l)) > 3 and re.sub(r'\W+', '', l.lower()) not in seen)
        if len(b) > 25: x.append('SHOPS: %s. %s' % (t, sq(b, 800)))
        else: x.append('SHOPS: ' + t)
    for a in o.get('dist', [])[:2]: x.append('SHOPS: %s. %s' % (a[0], sq(a[1], 700)))
    if o['db']: x.append('NOW: ' + sq(' ;; '.join('%s = %s' % (a, b) for a, b in o['db']), 1500))
    x.append('TEXT: ' + (old or '-')); return '\n'.join(x)
os.makedirs(W + '/gen', exist_ok=True); lf = W + '/gen/list.json'; L = json.load(open(lf)) if os.path.exists(lf) else {}; used = {p for v in L.values() for p in v}
todo = [p for p in F if p not in used]
if '--test' in sys.argv: todo = [p for p in sys.argv[sys.argv.index('--test') + 1].split(',') if p not in used]
sk = lambda p: (re.sub(r'[^A-Z0-9]', '', (re.findall(r'(?:ZD|DZ|TLW|WD|MG|NO\.?|\u2116)[\s-]*\w+', F[p]['name']) or [F[p]['name']])[0].upper()), int(p))
todo.sort(key=sk); cur = []; size = 0; k = len(L); T = 0
def flush():
    global cur, size, k
    if cur: k += 1; L['%03d' % k] = [p for p, b in cur]; open(W + '/gen/tr_in_%03d.txt' % k, 'w', encoding='utf-8').write(R + '\n\n'.join(b for p, b in cur) + '\n'); cur = []; size = 0
for p in todo:
    b = block(p); T += len(b)
    if cur and (size + len(b) > 30000 or len(cur) >= 12): flush()
    cur.append((p, b)); size += len(b)
flush(); json.dump(L, open(lf, 'w')); print(len(todo), 'cards,', T, 'characters of facts,', k, 'files')
