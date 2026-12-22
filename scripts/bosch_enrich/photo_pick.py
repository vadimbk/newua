#!/usr/bin/env python3
"""photo_pick.py <work dir>: photo_plan.json (maker photos per card) + the card photos of before_ls_dump.json -> photos_use.json
pid -> {main: file of img/, add: [files], drop_old: [image paths of the card that repeat the new main], src}. Up to 6 maker photos,
pictures under 300 px and repeats (imgsim >= 0.93) skipped; an old photo that repeats the new main is dropped (same picture, smaller)."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../unit_enrich'))
from imgsim import sig, sim
from concurrent.futures import ProcessPoolExecutor
W = sys.argv[1]; SKIP = {l.split('\t')[0] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'photo_skip.tsv')) if not l.startswith('#')}; IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../html/image/')
P = json.load(open(W + '/photo_plan.json')); D = json.load(open(W + '/before_ls_dump.json'))
def fname(u):
    b = os.path.basename(u); h = hashlib.md5((u + '\n').encode()).hexdigest()[:8]
    for c in (b, b[-80:]):
        f = os.path.join(W, 'img', h + '_' + c)
        if os.path.exists(f): return f
    return None
def card_sigs(pid):
    p = D[pid]; fs = ([p['image']] if p['image'] else []) + p['images']
    return pid, [(f, sig(IMG + f)) for f in fs if os.path.exists(IMG + f)], [(fname(u), sig(fname(u)) if fname(u) else None) for u in P[pid]['urls']] if pid in P else []
out = {}
with ProcessPoolExecutor(4) as ex:
    for pid, old, new in ex.map(card_sigs, list(P)):
        keep = []
        for f, s in new:
            if not f or not s or max(s[0], s[1]) < 300 or os.path.relpath(f, W) in SKIP: continue
            if any(sim(s, t) >= .93 for _, t in keep): continue
            keep.append((f, s))
            if len(keep) == 6: break
        if not keep or P[pid]['src'].startswith('inherit'): continue   # another kit of the same model: its photos show that kit, ours stay
        dr = {fname(u) for u in P[pid].get('drawing', [])}
        photo = [k for k in keep if k[0] not in dr and 'dimensional-drawing' not in k[0] and 'scope-of-supply' not in k[0]]
        main = photo[0] if photo else None   # no product photo of the maker: the old main stays, the drawings are added
        drop = [o for o, t in old if main and t and sim(main[1], t) >= .93]
        add = [f for f, s in keep if (not main or f != main[0]) and not any(t and sim(s, t) >= .93 for o, t in old)]
        if P[pid]['src'].startswith('inherit'): add = []   # another kit of the same model: only the photo of the tool itself
        out[pid] = {'main': os.path.relpath(main[0], W) if main else '', 'add': [os.path.relpath(f, W) for f in add], 'drop_old': drop, 'src': P[pid]['src'], 'old': [o for o, t in old]}
json.dump(out, open(W + '/photos_use.json', 'w'), indent=0)
print(len(out), 'cards;', sum(len(v['add']) + 1 for v in out.values()), 'maker photos;', sum(len(v['drop_old']) for v in out.values()), 'old repeats dropped')
