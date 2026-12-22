#!/usr/bin/env python3
"""locate.py <articles file> <out tsv> <locales comma> [threads]
For every article and locale ask bosch-professional.com/<loc>/products/x-<article>; writes article, locale, http code, final url. Read only."""
import sys, subprocess, concurrent.futures as cf
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'
arts = [l.split('\t')[0].strip() for l in open(sys.argv[1]) if l.strip()]
locs = sys.argv[3].split(',')
th = int(sys.argv[4]) if len(sys.argv) > 4 else 6
jobs = [(a, l) for a in arts for l in locs]
def f(j):
    a, l = j
    out = subprocess.run(['curl', '-s', '-o', '/dev/null', '-L', '-m', '25', '-A', UA, '-w', '%{http_code}\t%{url_effective}',
                          'https://www.bosch-professional.com/%s/products/x-%s' % (l, a)], capture_output=True, text=True).stdout
    return '%s\t%s\t%s' % (a, l, out)
with cf.ThreadPoolExecutor(th) as ex, open(sys.argv[2], 'w') as o:
    for r in ex.map(f, jobs): o.write(r + '\n'); o.flush()
