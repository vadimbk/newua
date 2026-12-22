"""orig_search.py search|fetch|match: clean originals of tcom-group photos that carry the centre TCOM logo and have no cables twin.

Jobs: save/tcom/fuse_20261222/tgc_jobs.json [[code, tcom-group image id]]. Work dir save/tcom/orig/.
  search  Yandex reverse image search (rpt=imageview&url=https://i.nexo.com.ua/<id>?q=82) through the PROXY* pool, 6 threads;
          the "sites with this picture" list (initialState.cbirSites.sites) -> orig/<id>.json; never repeated for a saved id
  fetch   candidates from other domains (tcom-group.com and its CDN carry the same logo) -> orig/<id>/<n>.<ext>, at most 12 per id
  match   the candidate aligned to the source (object box + ECC) and matching it outside the logo box (median < 6, 95th pct < 40),
          free of the logo outline inside it: only its logo box goes into the source -> orig/fin/<id>.png, orig/match.json"""
import html, json, os, random, re, subprocess, sys, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
ROOT = '/var/www/ls.radio-shop.com.ua'; OD = os.path.join(ROOT, 'save/tcom/orig'); os.makedirs(OD, exist_ok=True)
JOBS = json.load(open(os.path.join(ROOT, 'save/tcom/fuse_20261222/tgc_jobs.json')))
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
ENV = dict(l.strip().split('=', 1) for l in open(os.path.join(ROOT, '.env')) if '=' in l and not l.startswith('#'))
PROX = [ENV[k].strip().strip('"\'') for k in sorted(ENV) if re.fullmatch(r'PROXY\d+', k)]
SKIP = ('tcom-group.com', 'nexo.com.ua')
lock = threading.Lock()

def curl(url, out=None, proxy=None, t=40):
    cmd = ['curl', '-sL', '--compressed', '-m', str(t), '-A', UA, '-w', '%{http_code}']
    if proxy: cmd += ['-x', proxy]
    cmd += (['-o', out] if out else ['-o', '-']) + [url]
    r = subprocess.run(cmd, capture_output=True); s = r.stdout.decode('utf-8', 'replace')
    return (s[-3:], s[:-3]) if not out else (s[-3:], '')

def search(job):
    code, i = job; f = os.path.join(OD, i + '.json')
    if os.path.exists(f): return 'saved'
    u = 'https://yandex.com/images/search?rpt=imageview&url=' + urllib.parse.quote('https://i.nexo.com.ua/%s?q=82' % i, safe='')
    for _ in range(6):
        p = random.choice(PROX); code_, t = curl(u, proxy=p)
        if code_ == '200' and 'cbirSites' in t:
            for m in re.finditer(r'data-state="([^"]*)"', t):
                s = html.unescape(m.group(1))
                if '"cbirSites"' in s:
                    d = json.loads(s)['initialState'].get('cbirSites', {}).get('sites', [])
                    json.dump(d, open(f, 'w'), ensure_ascii=False); return 'ok %d' % len(d)
        time.sleep(2 + random.random() * 3)
    return 'fail'

def fetch(job):
    code, i = job; f = os.path.join(OD, i + '.json')
    if not os.path.exists(f): return 0
    d = os.path.join(OD, i); os.makedirs(d, exist_ok=True); n = 0
    urls = []
    for s in json.load(open(f)):
        u = (s.get('originalImage') or {}).get('url', '')
        if u and not any(k in u for k in SKIP) and u not in urls: urls.append(u)
    for k, u in enumerate(urls[:12]):
        ext = (re.search(r'\.(jpe?g|png|webp)(?:$|\?)', u.lower()) or [None, 'jpg'])[1]; out = os.path.join(d, '%02d.%s' % (k, ext))
        if os.path.exists(out): n += 1; continue
        c, _ = curl(u, out=out, t=30)
        if c != '200' and os.path.exists(out): os.remove(out)
        elif os.path.exists(out): n += 1
    json.dump(urls[:12], open(os.path.join(d, 'urls.json'), 'w'))
    return n

def match(job):
    """the candidate is aligned to the source by the trimmed object box (ECC refinement); accepted when it matches the source closely
    outside the logo box and has no logo outline inside it; then only the logo box of the candidate is pasted into the source"""
    import cv2, numpy as np
    code, i = job; d = os.path.join(OD, i); src = os.path.join(ROOT, 'save/tcom/img', i + '.jpg')
    if not os.path.isdir(d): return i, None
    y = cv2.imread(src); Y = y.astype(np.float32); BOX = (206, 294, 142, 358)
    e5 = lambda q: float(np.abs(np.diff(q[:, 153:157].mean(2), axis=1))[217:282].max(1).mean()) + float(np.abs(np.diff(q[:, 343:347].mean(2), axis=1))[217:282].max(1).mean())
    def bbox(im):
        g = im.mean(2) if im.ndim == 3 else im; ys, xs = np.nonzero(g < 235)
        return (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1) if len(ys) > 50 else None
    by = bbox(Y); ey = e5(Y); out = np.ones((500, 500), bool); out[BOX[0] - 6:BOX[1] + 6, BOX[2] - 6:BOX[3] + 6] = False; best = None
    for f in sorted(os.listdir(d)):
        if f == 'urls.json': continue
        x = cv2.imread(os.path.join(d, f))
        if x is None or by is None: continue
        bx = bbox(x.astype(np.float32))
        if bx is None: continue
        hy, wy = by[1] - by[0], by[3] - by[2]; hx, wx = bx[1] - bx[0], bx[3] - bx[2]
        if abs(np.log((hx / wx) / (hy / wy))) > .04: continue
        # affine from the candidate object box to the source object box, refined by ECC on grey
        sx, sy = wy / wx, hy / hx; A = np.float32([[sx, 0, by[2] - bx[2] * sx], [0, sy, by[0] - bx[0] * sy]])
        X = cv2.warpAffine(x, A, (500, 500), flags=cv2.INTER_AREA if sx < 1 else cv2.INTER_CUBIC, borderValue=(255, 255, 255)).astype(np.float32)
        try:
            w = np.eye(2, 3, dtype=np.float32); _, w = cv2.findTransformECC(Y.mean(2).astype(np.float32), X.mean(2).astype(np.float32), w, cv2.MOTION_AFFINE,
                                                                        (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-5), out.astype(np.uint8), 3)
            X = cv2.warpAffine(X, w, (500, 500), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderValue=(255, 255, 255))
        except cv2.error: pass
        D = np.abs(X - Y).max(2)[out]; p50, p95 = float(np.median(D)), float(np.percentile(D, 95)); ex = e5(X)
        if p50 < 6 and p95 < 40 and ex < .35 * ey and (best is None or p95 < best[2]): best = (f, p50, p95, ex, X)
    if not best: return i, None
    f, p50, p95, ex, X = best; m = np.zeros((500, 500), np.float32); m[BOX[0]:BOX[1], BOX[2]:BOX[3]] = 1; m = cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7), np.uint8)), (0, 0), 3)[..., None]
    os.makedirs(os.path.join(OD, 'fin'), exist_ok=True); cv2.imwrite(os.path.join(OD, 'fin', i + '.png'), (m * X + (1 - m) * Y).round().clip(0, 255).astype(np.uint8))
    return i, [os.path.join(d, f), round(p50, 1), round(p95, 1), round(ex, 1), round(ey, 1)]

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'search':
        with ThreadPoolExecutor(6) as ex: R = list(ex.map(search, JOBS))
        import collections; print(collections.Counter(r.split()[0] for r in R))
    elif cmd == 'fetch':
        with ThreadPoolExecutor(8) as ex: R = list(ex.map(fetch, JOBS))
        print('ids with candidates', sum(1 for r in R if r), 'files', sum(R))
    else:
        R = [match(j) for j in JOBS]; M = {i: b for i, b in R if b}
        json.dump(M, open(os.path.join(OD, 'match.json'), 'w'), indent=1); print('matched', len(M), 'of', len(JOBS))
