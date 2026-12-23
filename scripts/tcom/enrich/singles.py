"""singles.py <work dir> <out dir>: gallery photos of Tcom cards from the supplier photos that have no clean twin (2026-12-22).

Sources in the fuse dir (save/tcom/fuse_20261222, built on CT 185):
  fin_s5/<cables id>.png  - cables.kiev.ua copy only, cleaned by run_single5.py (layout, strength, softness, corner Tcom logo)
  fin_tw/<tcom-group id>.png - pairs fuse7 rejected (copies do not line up): the cables twin cleaned by run_single5.py
check5.json / check6.json list leftovers (logo still found, the text grid still correlating, the text lattice still repeating): skipped.
Photos that repeat the card's current main or gallery photos (imgsim > 0.65, the current state read from the DB) or each other
are dropped. Files go to image/catalog/product/Tcom/gal/<code>_g<n>.jpg, n after the highest existing number; nothing overwritten.
--fuse=<dir>: another fuse dir (default save/tcom/fuse_20261222).
--list=<tsv>: code and path of each cleaned picture instead of the sources above (originals, FLUX, grid, odd-size).
Output <out dir>/content.json for tcom_enrich.php (photos only: no texts, no attributes) and singles.tsv (pid, code, source, file)."""
import glob, json, os, re, subprocess, sys
ROOT = '/var/www/ls.radio-shop.com.ua'
sys.path.insert(0, os.path.join(ROOT, 'scripts/unit_enrich')); from imgsim import sig, sim
W, OUT = sys.argv[1:3]; LIST = next((a.split('=', 1)[1] for a in sys.argv[3:] if a.startswith('--list=')), None); FUSE = next((a.split('=', 1)[1] for a in sys.argv[3:] if a.startswith('--fuse=')), os.path.join(ROOT, 'save/tcom/fuse_20261222')); IMG = os.path.join(ROOT, 'html/image/'); DIR = 'catalog/product/Tcom/gal/'
os.makedirs(OUT, exist_ok=True)
fn = lambda code: re.sub(r'[^A-Za-z0-9.+-]', '_', code)
bad = {(d, i) for d, i, l, c in json.load(open(os.path.join(FUSE, 'check5.json'))) if l > 0 or c > .15}
# check6.py: the text lattice still repeats in the fine detail (rows 69 px, columns 162-176 px apart) and was not halved
bad |= {(d, i) for d, i, r, q in json.load(open(os.path.join(FUSE, 'check6.json'))) if r > .1 and r > .5 * q}
src = {}   # code -> [(dir, id)]
if LIST:   # --list=<tsv code, path of a cleaned picture>: only these
    for l in open(LIST):
        c, pth = l.rstrip('\n').split('\t'); src.setdefault(c, []).append((os.path.dirname(pth), os.path.basename(pth).rsplit('.', 1)[0], pth))
for code, i, kind in ([] if LIST else json.load(open(os.path.join(FUSE, 'single_jobs.json')))):
    if kind.startswith('cables') and ('fin_s5', i) not in bad and os.path.exists(os.path.join(FUSE, 'fin_s5', i + '.png')):
        src.setdefault(code, []).append(('fin_s5', i))
for code, ti, ci in ([] if LIST else json.load(open(os.path.join(FUSE, 'twin_jobs.json')))):
    if ('fin_tw', ti) not in bad and os.path.exists(os.path.join(FUSE, 'fin_tw', ti + '.png')):
        src.setdefault(code, []).append(('fin_tw', ti))
F = json.load(open(os.path.join(W, 'facts.json'))); pids = {}
for pid, f in F.items(): pids.setdefault(f['codes'][0], []).append(pid)
want = sorted({p for c in src for p in pids.get(c, [])}, key=int)
php = ("require 'html/config.php'; $m=new mysqli(DB_HOSTNAME,DB_USERNAME,DB_PASSWORD,DB_DATABASE); $m->set_charset('utf8mb4'); $o=[];"
       "foreach (explode(',', $argv[1]) as $p) { $p=(int)$p; $r=$m->query(\"SELECT image FROM oc_product WHERE product_id=$p\")->fetch_row(); $o[$p]=$r ? [$r[0]] : [];"
       "$q=$m->query(\"SELECT image FROM oc_product_image WHERE product_id=$p\"); while ($x=$q->fetch_row()) $o[$p][]=$x[0]; } echo json_encode($o);")
cur = json.loads(subprocess.run(['/usr/local/lsws/lsphp74/bin/php', '-r', php, ','.join(want)], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
C = {}; rows = []; st = {'codes': len(src), 'cards': 0, 'photos': 0, 'copies dropped': 0, 'code without card': 0}
for code, L in sorted(src.items()):
    if code not in pids: st['code without card'] += 1; continue
    for pid in pids[code]:
        have = [os.path.join(IMG, x) for x in cur.get(pid, []) if x]; sigs = [g for g in (sig(x) for x in have if os.path.exists(x)) if g]
        n = max([int(m.group(1)) for x in glob.glob(os.path.join(IMG, DIR, fn(code) + '_g*.jpg')) for m in [re.search(r'_g(\d+)\.jpg$', x)] if m] + [0])
        extra = []
        for t in L:
            d, i = t[:2]; p = t[2] if len(t) > 2 else os.path.join(FUSE, d, i + '.png'); g = sig(p)
            if not g or any(sim(g, h) > 0.65 for h in sigs): st['copies dropped'] += 1; continue
            sigs.append(g); n += 1; dst = '%s%s_g%d.jpg' % (DIR, fn(code), n); out = os.path.join(IMG, dst)
            if os.path.exists(out): sys.exit('exists: ' + out)
            subprocess.run(['nice', '-n', '19', 'convert', p, '-strip', '-quality', '90', out + '.tmp.jpg'], check=True, env={**os.environ, 'MAGICK_THREAD_LIMIT': '1'})
            os.rename(out + '.tmp.jpg', out); extra.append(dst); rows.append((pid, code, os.path.relpath(p, ROOT), dst))
        if extra: C[pid] = {'desc': {}, 'attrs': [], 'del_ids': [], 'main': '', 'extra': extra}; st['cards'] += 1; st['photos'] += len(extra)
json.dump(C, open(os.path.join(OUT, 'content.json'), 'w'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'singles.tsv'), 'w').write(''.join('\t'.join(r) + '\n' for r in rows)); print(st)
