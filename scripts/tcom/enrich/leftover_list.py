"""leftover_list.py: rebuild the list of supplier photos left off the Tcom cards on 2026-12-22 -> save/tcom/leftover_20261222/list.tsv
(code, supplier image id, kind, source file). Read-only on the earlier work files.
grid_removed    gallery files deleted for TCOM-GROUP grid residue (single2/g_delete.json)
grid_not_added  the other yellow charger photos of the same cards that never reached a gallery
flux_own_mark   FLUX repainted its own Tcom mark; in no list and in no gallery
odd_size        odd-size photos never listed for a gallery, watermark seen by eye
cables_only     flagged by check5/check6, not accepted, never listed for a gallery"""
import json, os
ROOT = '/var/www/ls.radio-shop.com.ua'; F = ROOT + '/save/tcom/fuse_20261222/'; D = ROOT + '/save/tcom_enrich_20261222/'; OUT = ROOT + '/save/tcom/leftover_20261222'
J = lambda f: json.load(open(f))
used, listed = {}, set()
for n in ['single', 'single2', 'single3', 'single4']:
    for l in open(D + n + '/singles.tsv'):
        pid, code, src, dst = l.rstrip('\n').split('\t'); used[os.path.basename(src).rsplit('.', 1)[0]] = dst
    if os.path.exists(D + n + '_list.tsv'):
        listed |= {os.path.basename(l.rstrip('\n').split('\t')[1]).rsplit('.', 1)[0] for l in open(D + n + '_list.tsv')}
code = {}
for c, i, _ in J(F + 'single_jobs.json'): code[i] = c
for c, i, _ in J(F + 'twin_jobs.json'): code.setdefault(i, c)
odd = J(F + 'odd_kind.json')
for o in odd: code.setdefault(o[1], o[0])
rows = []
deleted = {x[1] for x in J(D + 'single2/g_delete.json')}
rows += [(i, 'grid_removed') for i, dst in used.items() if dst in deleted]
rows += [(i, 'grid_not_added') for i in ['DDMTUAK7A', 'QVehxKbTQ', 'Xwir0g640', 'u4kzFM_-0']]
rows += [(i, 'flux_own_mark') for i in ['29omnHk18', 'hxu1CatgV']]
rows += [(o[1], 'odd_size') for o in odd if o[1] not in used and o[1] not in listed]
acc = {os.path.basename(p)[:-4] for c, p in J(F + 'flag_accepted.json')}
have = {i for i, _ in rows}
rows += [(i, 'cables_only') for d, i in J(F + 'flagged.json') if i not in acc and i not in used and i not in listed and i not in have]
with open(OUT + '/list.tsv', 'w') as f:
    for i, k in rows:
        p = 'save/tcom/img/%s.jpg' % i; assert os.path.exists(ROOT + '/' + p), p
        f.write('\t'.join((code[i], i, k, p)) + '\n')
import collections; print(len(rows), collections.Counter(k for _, k in rows))
