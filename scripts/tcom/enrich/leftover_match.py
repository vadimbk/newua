"""leftover_match.py (run with python3 -I): align every downloaded candidate to its source picture (SIFT + similarity transform),
compare at small scale and write found.tsv, notfound.tsv, clean/<id>.<ext>, sheet_*.jpg in save/tcom/leftover_20261222.
A candidate counts when the shot matches (median difference < 7, 90th percentile < 35 at 250 px), it covers the whole object, its long
side and the product in it are not smaller than in the source. Watermarks and shop text are judged by eye: reject.json
{"image id": {"candidate number": "why"}} removes candidates, accept.json {"image id": ["candidate number", "note"]} takes a candidate
chosen by eye whatever the automatic rules say (the note goes into the score column). "report" rebuilds the outputs from match.json."""
import sys
sys.path.append('/var/www/ls.radio-shop.com.ua/save/tcom/pylib')
import cv2, glob, json, os, shutil, numpy as np
ROOT = '/var/www/ls.radio-shop.com.ua'; OD = ROOT + '/save/tcom/leftover_20261222'
cv2.setNumThreads(1); cv2.setRNGSeed(1)
ROWS = [l.rstrip('\n').split('\t') for l in open(OD + '/list.tsv')]
sift = cv2.SIFT_create(nfeatures=2500, contrastThreshold=.02)

def load(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if im is None: return None
    if im.dtype != np.uint8: im = (im / 257).astype(np.uint8)
    if im.ndim == 2: return cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 4:
        a = im[..., 3:] / 255.0; return (im[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
    return im

def match(y, ky, dy, x):
    H, W = y.shape[:2]; h, w = x.shape[:2]
    k = min(1.0, 900 / max(h, w)); xs = cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else x
    kx, dx = sift.detectAndCompute(cv2.cvtColor(xs, cv2.COLOR_BGR2GRAY), None)
    if dx is None or dy is None or len(kx) < 8: return None
    m = [a[0] for a in cv2.BFMatcher().knnMatch(dy, dx, k=2) if len(a) == 2 and a[0].distance < .8 * a[1].distance]
    if len(m) < 8: return None
    P = np.float32([kx[a.trainIdx].pt for a in m]); Q = np.float32([ky[a.queryIdx].pt for a in m])
    A, inl = cv2.estimateAffinePartial2D(P, Q, ransacReprojThreshold=2.5, maxIters=4000)
    if A is None or inl.sum() < 8: return None
    s = float(np.hypot(A[0, 0], A[1, 0]))          # candidate (resized) px -> source px
    if not .05 < s < 8 or abs(np.degrees(np.arctan2(A[1, 0], A[0, 0]))) > 3: return None
    # shrink with area averaging first, then warp
    pre = min(1.0, s); xr = cv2.resize(xs, None, fx=pre, fy=pre, interpolation=cv2.INTER_AREA) if pre < 1 else xs
    B = A.copy(); B[:, :2] /= pre
    X = cv2.warpAffine(xr, B, (W, H), flags=cv2.INTER_LINEAR, borderValue=(255, 255, 255))
    V = cv2.warpAffine(np.full(xr.shape[:2], 255, np.uint8), B, (W, H), flags=cv2.INTER_NEAREST) > 0
    bg = np.median(np.concatenate([y[0], y[-1], y[:, 0], y[:, -1]]), axis=0)
    obj = np.abs(y.astype(np.float32) - bg).max(2) > 25
    cover = float(V[obj].mean()) if obj.sum() > 50 else float(V.mean())
    k2 = min(1.0, 250 / max(H, W))
    sm = lambda q: cv2.GaussianBlur(cv2.resize(q, None, fx=k2, fy=k2, interpolation=cv2.INTER_AREA), (0, 0), .7).astype(np.float32)
    D = np.abs(sm(X) - sm(y)).max(2)
    v = cv2.resize(V.astype(np.uint8), (D.shape[1], D.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    if v.sum() < 500: return None
    return dict(p50=round(float(np.median(D[v])), 1), p90=round(float(np.percentile(D[v], 90)), 1), p98=round(float(np.percentile(D[v], 98)), 1),
                cover=round(cover, 3), prod=round(s * k, 3), size=[w, h], inl=int(inl.sum()), M=(A * np.array([[k, k, 1]])).tolist())

def ext(p):
    b = open(p, 'rb').read(12)
    return 'jpg' if b[:2] == b'\xff\xd8' else 'png' if b[:4] == b'\x89PNG' else 'webp'

def run_all():
    R = json.load(open(OD + '/match.json')) if os.path.exists(OD + '/match.json') else {}
    done = json.load(open(OD + '/seen.json')) if os.path.exists(OD + '/seen.json') else {}
    for code, i, kind, src in ROWS:
        y = load(ROOT + '/' + src); ky, dy = sift.detectAndCompute(cv2.cvtColor(y, cv2.COLOR_BGR2GRAY), None)
        r = R.get(i, {})
        for f in sorted(glob.glob(OD + '/cand/%s/*.img' % i)):
            if os.path.basename(f)[:-4] in R.get(i, {}) or os.path.basename(f) in done.get(i, []): continue
            x = load(f)
            if x is None: continue
            g = match(y, ky, dy, x)
            if g: r[os.path.basename(f)[:-4]] = g
        R[i] = r; done[i] = sorted(os.path.basename(f) for f in glob.glob(OD + '/cand/%s/*.img' % i)); print(i, len(r), flush=True)
    json.dump(R, open(OD + '/match.json', 'w')); json.dump(done, open(OD + '/seen.json', 'w'))

def shot(g):
    return g['p50'] < 7 and g['p90'] < 35 and g['cover'] >= .96

def big(g, W, H):
    return max(g['size']) >= .99 * max(W, H) and g['prod'] <= 1.04

def tile(im, lab, T=360):
    c = np.full((T + 20, T, 3), 255, np.uint8)
    if im is not None:
        h, w = im.shape[:2]; k = T / max(h, w); r = cv2.resize(im, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
        c[20:20 + r.shape[0], :r.shape[1]] = r
    cv2.putText(c, lab, (3, 14), 0, .42, (0, 0, 0), 1); cv2.rectangle(c, (0, 0), (T - 1, T + 19), (90, 90, 90), 1)
    return c

def report():
    R = json.load(open(OD + '/match.json'))
    rej = json.load(open(OD + '/reject.json')) if os.path.exists(OD + '/reject.json') else {}
    shutil.rmtree(OD + '/clean', ignore_errors=True); os.makedirs(OD + '/clean')
    for f in glob.glob(OD + '/sheet_*.jpg'): os.remove(f)
    acc = json.load(open(OD + '/accept.json')) if os.path.exists(OD + '/accept.json') else {}
    seen_by_eye = json.load(open(OD + '/notes.json')) if os.path.exists(OD + '/notes.json') else {}
    found, notf, pairs = [], [], []
    for code, i, kind, src in ROWS:
        y = load(ROOT + '/' + src); H, W = y.shape[:2]; urls = json.load(open(OD + '/cand/%s/urls.json' % i))
        same = {n: g for n, g in R[i].items() if shot(g)}
        ok = [(n, g) for n, g in same.items() if big(g, W, H) and n not in rej.get(i, {})]
        note = ''
        if i in acc: ok = [(acc[i][0], R[i][acc[i][0]])]; note = ' NOTE: ' + acc[i][1]
        if ok:
            # the closest shot wins; among near-equal ones the largest picture
            best = min(g['p90'] for _, g in ok)
            n, g = max([(n, g) for n, g in ok if g['p90'] <= best + 4], key=lambda a: (min(1 / a[1]['prod'], 4), -a[1]['p90']))
            f = OD + '/cand/%s/%s.img' % (i, n); out = 'save/tcom/leftover_20261222/clean/%s.%s' % (i, ext(f))
            shutil.copyfile(f, ROOT + '/' + out)
            found.append((code, i, kind, out, urls[n][0], 'p50=%s p90=%s size=%dx%d%s' % (g['p50'], g['p90'], *g['size'], note)))
            pairs.append((tile(y, '%s %s %s %dx%d' % (code, i, kind, W, H)), tile(load(f), 'cand %s %dx%d p90=%s' % (n, *g['size'], g['p90']))))
        else:
            if not urls: why = 'search gave no candidates from other domains'
            elif i in rej and any(n in same for n in rej[i]): why = 'same shot found, rejected by eye: ' + '; '.join(sorted(set(rej[i].values())))
            elif same: why = 'same shot found only smaller than the source (best %dx%d)' % tuple(max((g['size'] for g in same.values()), key=max))
            elif i in rej: why = 'rejected by eye: ' + '; '.join(sorted(set(rej[i].values())))
            else: why = 'no candidate shows the same shot (%d URLs tried)' % len(urls)
            if i in seen_by_eye: why += '; by eye: ' + seen_by_eye[i]
            notf.append((code, i, kind, src, why))
    open(OD + '/found.tsv', 'w').write(''.join('\t'.join(r) + '\n' for r in found))
    open(OD + '/notfound.tsv', 'w').write(''.join('\t'.join(r) + '\n' for r in notf))
    for s in range(0, len(pairs), 12):
        P = [np.hstack(p) for p in pairs[s:s + 12]]
        while len(P) % 2: P.append(np.full_like(P[0], 255))
        gap = np.zeros((P[0].shape[0], 10, 3), np.uint8)
        cv2.imwrite(OD + '/sheet_%02d.jpg' % (s // 12 + 1), np.vstack([np.hstack((P[k], gap, P[k + 1])) for k in range(0, len(P), 2)]))
    import collections
    print('found', len(found), collections.Counter(r[2] for r in found)); print('not found', len(notf), collections.Counter(r[2] for r in notf))

if __name__ == '__main__':
    if 'report' not in sys.argv or not os.path.exists(OD + '/match.json'): run_all()
    report()
