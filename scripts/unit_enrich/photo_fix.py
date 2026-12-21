#!/usr/bin/env python3
"""photo_fix.py <dir> [plan]: decisions made on the contact sheets (photo_fix.tsv). Without "plan": photos_use.json is corrected (from
photos_use_raw.json). With "plan": present photos of another model are added to the rows that plan_ls.json deletes."""
import json, os, shutil, sys
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
R = [(l.rstrip('\n').split('\t') + [''] * 5)[:5] for l in open(f'{HERE}/photo_fix.tsv') if l.strip() and not l.startswith('#')]
if sys.argv[2:] == ['plan']:
    P = json.load(open(f'{D}/plan_ls.json'))
    for p, _, _, dl, _ in R:
        if dl == 'y': c = P['cards'][p]; c['empty'] = sorted(set(c['empty']) | {int(r['product_image_id']) for r in c['before']['images']}); print(p, 'rows to delete', c['empty'])
    json.dump(P, open(f'{D}/plan_ls.json', 'w'), ensure_ascii=False); sys.exit()
raw = f'{D}/photos_use_raw.json'
if not os.path.exists(raw): shutil.copy(f'{D}/photos_use.json', raw)
U = json.load(open(raw)); n = 0
for p, drop, main, _, _ in R:
    k = {int(x) for x in drop.split(',') if x}; assert max(k, default=0) <= len(U[p]['extra']), p
    n += len(k); U[p]['extra'] = [g for i, g in enumerate(U[p]['extra'], 1) if i not in k]
    if main: assert os.path.exists(f'{D}/img/{main}'); U[p]['main'] = main
U = {p: u for p, u in U.items() if u['main'] or u['extra']}; json.dump(U, open(f'{D}/photos_use.json', 'w'), indent=1)
print('cards', len(U), 'main', sum(bool(u['main']) for u in U.values()), 'added', sum(len(u['extra']) for u in U.values()), 'dropped', n)
