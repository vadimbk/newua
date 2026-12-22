#!/usr/bin/env python3
"""photos.py <work dir> pairs|fuse|pick: supplier gallery photos of Tcom cards, cleaned of the watermarks by the method of 2026-12-20.

Both supplier sites carry the SAME photo with DIFFERENT marks at fixed places of the 500x500 frame; the fuse scripts of
save/tcom/new (clean1.py -> jobs.json, fuse7.py -> fin7/<tcom-group id>.png, fuse8.py removes dots) take every pixel from the copy
that has no mark there. Photos that exist on one site only are skipped (Vadym 2026-12-22). The scripts are used as they are:
they run in save/tcom/fuse_<date> (symbolic links to them and to the mark maps, img -> save/tcom/img, ../photo = save/tcom/photo).

  pairs  facts.json (facts.py, tg photo ids) + save/tcom/content/pages.jsonl galleries -> <fuse dir>/pairs.json
         {code: [[tg id, cables id or null, share of equal pixels]]}; needs save/tcom/img/<id>.jpg (tcom_tg_fetch.py images)
  fuse   runs clean1.py, fuse7.py, fuse8.py in the fuse dir (8 processes, about 1 s per photo)
  pick   <W>/photos.json {code: [fin7 files]}: cleaned photos minus copies of the card's own photos and of each other (imgsim > 0.65)
Options: --fuse=<dir> (default save/tcom/fuse_20261222), --codes=<file> (pairs: only these codes)."""
import gzip, json, os, re, subprocess, sys
ROOT = '/var/www/ls.radio-shop.com.ua'
sys.path.insert(0, os.path.join(ROOT, 'save/tcom/pylib'))
W, CMD = sys.argv[1], sys.argv[2]
CODES = set(open(next(a.split('=', 1)[1] for a in sys.argv[3:] if a.startswith('--codes='))).read().split()) if any(a.startswith('--codes=') for a in sys.argv[3:]) else None
FUSE = next((a.split('=', 1)[1] for a in sys.argv[3:] if a.startswith('--fuse=')), os.path.join(ROOT, 'save/tcom/fuse_20261222'))
IMG = os.path.join(ROOT, 'save/tcom/img')
NEW = os.path.join(ROOT, 'save/tcom/new')


def setup():
    os.makedirs(os.path.join(FUSE, 'fin7'), exist_ok=True)
    for f in ('clean1.py', 'fuse4.py', 'fuse5.py', 'fuse6.py', 'fuse7.py', 'fuse8.py', 'marks3.npz', 'marks2.npz'):
        d = os.path.join(FUSE, f)
        if not os.path.exists(d): os.symlink(os.path.join(NEW, f), d)
    if not os.path.exists(os.path.join(FUSE, 'img')): os.symlink(IMG, os.path.join(FUSE, 'img'))


def cab_gallery(code):
    f = os.path.join(ROOT, 'save/tcom/pages/ru', code.replace('/', '_') + '.html.gz')
    if not os.path.exists(f): return []
    s = gzip.open(f, 'rt', encoding='utf-8', errors='replace').read()
    return list(dict.fromkeys(re.findall(r'class="thumbnail" href="https://i\.nexo\.com\.ua/([^?"]+)', s)))


def pairs():
    import cv2, numpy as np
    setup(); F = json.load(open(os.path.join(W, 'facts.json'))); P = {}; miss = set()
    rd = lambda i: cv2.imread(os.path.join(IMG, i + '.jpg')) if os.path.exists(os.path.join(IMG, i + '.jpg')) else miss.add(i)
    for f in F.values():
        code = f['codes'][0]
        if CODES and code not in CODES: continue
        tg, cab = f.get('tg', {}).get('photos', []), cab_gallery(code)
        if not tg or not cab: continue
        A = {i: rd(i) for i in tg + cab}
        r = []
        for t in tg:
            best = (0, None)
            for b in cab:
                x, y = A[t], A[b]
                if x is None or y is None or x.shape != y.shape: continue
                s = float((np.abs(x.astype(np.int16) - y).max(2) < 14).mean())
                if s > best[0]: best = (s, b)
            r.append([t, best[1] if best[0] > .6 else None, round(best[0], 2)])
        P[code] = r
    json.dump(P, open(os.path.join(FUSE, 'pairs.json'), 'w'))
    n = [x for v in P.values() for x in v]
    print('codes', len(P), 'tcom-group photos', len(n), 'with a cables twin', sum(x[1] is not None for x in n), 'files missing', len(miss))
    if miss: open(os.path.join(FUSE, 'missing_ids.txt'), 'w').write('\n'.join(sorted(miss)) + '\n')


def fuse():
    setup()
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, 'save/tcom/pylib'))
    for s in ('clean1.py', 'fuse7.py', 'fuse8.py'):
        print('run', s, flush=True); subprocess.run(['python3', s], cwd=FUSE, env=env, check=True)


def pick():
    sys.path.insert(0, os.path.join(ROOT, 'scripts/unit_enrich')); from imgsim import sig, sim
    F = json.load(open(os.path.join(W, 'facts.json'))); D = json.load(open(os.path.join(W, 'dump_ls_0.json')))
    P = json.load(open(os.path.join(FUSE, 'pairs.json'))); out = {}; st = {'cards': 0, 'photos': 0, 'dropped as copies': 0}
    for pid, f in F.items():
        code = f['codes'][0]
        if code not in P: continue
        c = D.get(pid, {}); have = [os.path.join(ROOT, 'html/image', x) for x in [c.get('image', '')] + c.get('images', []) if x]
        sigs = [g for g in (sig(x) for x in have if os.path.exists(x)) if g]; keep = []
        for t, b, s in P[code]:
            fp = os.path.join(FUSE, 'fin7', t + '.png')
            if not b or not os.path.exists(fp): continue
            g = sig(fp)
            if not g or any(sim(g, h) > 0.65 for h in sigs): st['dropped as copies'] += 1; continue
            sigs.append(g); keep.append(os.path.relpath(fp, ROOT))
        if keep: out[code] = keep; st['cards'] += 1; st['photos'] += len(keep)
    json.dump(out, open(os.path.join(W, 'photos.json'), 'w'), indent=1); print(st)


{'pairs': pairs, 'fuse': fuse, 'pick': pick}[CMD]()
