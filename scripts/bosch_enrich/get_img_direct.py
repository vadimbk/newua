#!/usr/bin/env python3
"""get_img_direct.py <work dir> [threads]: photos of photo_urls.txt without a proxy, from the start of the list (get_img_proxy.py goes from
the end); same file names. A 404 of a .../full/... URL is retried at 1434x828."""
import hashlib, os, subprocess, sys, concurrent.futures as cf
W = sys.argv[1]; th = int(sys.argv[2]) if len(sys.argv) > 2 else 4
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
def name(u):  # same as get_img_proxy.py; Bosch file names of 200+ bytes are cut to their last 80 characters
    b = os.path.basename(u); return os.path.join(W, 'img', hashlib.md5((u + '\n').encode()).hexdigest()[:8] + '_' + (b if len(b) < 200 else b[-80:]))
urls = list(dict.fromkeys(open(os.path.join(W, 'photo_urls.txt')).read().split()))
def get(u, alt=None):
    f = name(u)
    if os.path.exists(f): return 'have'
    tmp = f + '.d.part'
    r = subprocess.run(['curl', '-sL', '--connect-timeout', '15', '-m', '90', '-A', UA, '-o', tmp, '-w', '%{http_code} %{content_type}', alt or u], capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.startswith('200 image'): os.replace(tmp, f); return 'ok' + (' alt' if alt else '')
    if os.path.exists(tmp): os.remove(tmp)
    if r.stdout.startswith('404') and not alt and '/full/' in u: return get(u, u.replace('/full/', '/1434x828/'))
    return 'fail ' + r.stdout
with cf.ThreadPoolExecutor(th) as ex:
    for u, r in zip(urls, ex.map(get, urls)):
        if r not in ('have', 'ok'): print(r, u, flush=True)
print('done')
