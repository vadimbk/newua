#!/usr/bin/env python3
"""photo_conv.py <dir> <image root>: the photos of plan_ls.json converted in parallel (same names and options as unit_enrich.php apply,
which then finds the files ready)."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
D, IMG = sys.argv[1:3]; P = json.load(open(f'{D}/plan_ls.json'))['cards']; F = sorted({x for c in P.values() for x in [c['main']] + c['extra'] if x})
def dst(f): return 'catalog/product/uni-t/' + re.sub(r'[^a-z0-9]+', '-', re.sub(r'^[0-9a-f]{8}_', '', f.rsplit('.', 1)[0]).lower().encode().decode('latin1')).strip('-') + '-' + f[:4] + '.jpg'
def go(f):
    o = f'{IMG}/{dst(f)}'
    if os.path.exists(o): return 0
    t = o + '.tmp.jpg'; subprocess.run(['convert', f'{D}/img/{f}', '-background', 'white', '-flatten', '-strip', '-resize', '1600x1600>', '-quality', '88', t], check=True, env={**os.environ, 'MAGICK_THREAD_LIMIT': '1'}); os.rename(t, o); return 1
with ThreadPoolExecutor(6) as ex: print(len(F), 'photos,', sum(ex.map(go, F)), 'converted; names', len({dst(f) for f in F}))
