#!/usr/bin/env python3
"""fetch_live.py <jobs tsv: article<TAB>locale> <out dir> [threads]: saves bosch-professional.com/<locale>/products/x-<article>
to <out>/<locale with _>/<article>.html (skips files already there). Read only on the site."""
import sys, os, subprocess, concurrent.futures as cf
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'
jobs = [l.rstrip('\n').split('\t')[:2] for l in open(sys.argv[1]) if l.strip()]
out = sys.argv[2]; th = int(sys.argv[3]) if len(sys.argv) > 3 else 6
def f(j):
    a, loc = j
    d = os.path.join(out, loc.replace('/', '_')); os.makedirs(d, exist_ok=True)
    fn = os.path.join(d, a + '.html')
    if os.path.exists(fn) and os.path.getsize(fn) > 10000: return a, loc, 'have'
    r = subprocess.run(['curl', '-s', '-L', '-m', '40', '-A', UA, '-o', fn + '.part', '-w', '%{http_code}\t%{url_effective}',
                        'https://www.bosch-professional.com/%s/products/x-%s' % (loc, a)], capture_output=True, text=True).stdout
    if r.startswith('200'): os.rename(fn + '.part', fn)
    else:
        try: os.remove(fn + '.part')
        except OSError: pass
    return a, loc, r
with cf.ThreadPoolExecutor(th) as ex:
    for a, loc, r in ex.map(f, jobs): print(a, loc, r, sep='\t', flush=True)
