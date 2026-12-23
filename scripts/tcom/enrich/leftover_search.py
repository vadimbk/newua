"""leftover_search.py: Yandex reverse image search and candidate download for save/tcom/leftover_20261222/list.tsv (run with python3 -I).
Every picture is searched by its supplier image id and, when it has one, by its cables.kiev.ua twin. Results -> search/<id>.json
(URLs, never repeated once saved), files -> cand/<id>/<n>.<ext> with cand/<id>/urls.json. Supplier domains are skipped. The first pass takes 60 URLs a picture,
--rest then takes all the other URLs of the pictures listed in notfound.tsv."""
import sys
sys.path.append('/var/www/.local/lib/python3.11/site-packages')
import curl_cffi, html, json, os, random, re, subprocess, time, urllib.parse
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
from concurrent.futures import ThreadPoolExecutor
ROOT = '/var/www/ls.radio-shop.com.ua'; OD = ROOT + '/save/tcom/leftover_20261222'
os.makedirs(OD + '/search', exist_ok=True)
ENV = dict(l.strip().split('=', 1) for l in open(ROOT + '/.env') if '=' in l and not l.startswith('#'))
PROX = [ENV[k].strip().strip('"\'') for k in sorted(ENV) if re.fullmatch(r'PROXY\d+', k)]
CAP = 60; ONLY = None
if '--rest' in sys.argv:          # second pass: every remaining URL of the pictures in notfound.tsv
    CAP = 1000; ONLY = {l.split('\t')[1] for l in open(OD + '/notfound.tsv')}
SKIP = ('tcom-group', 'nexo.com.ua', 'cables.kiev.ua', 'avatars.mds.yandex')
ROWS = [l.rstrip('\n').split('\t') for l in open(OD + '/list.tsv')]
twin = {t: c for _, t, c in json.load(open(ROOT + '/save/tcom/fuse_20261222/twin_jobs.json'))}

def search(i):
    f = OD + '/search/%s.json' % i
    if os.path.exists(f): return 'saved'
    u = 'https://yandex.com/images/search?rpt=imageview&url=' + urllib.parse.quote('https://i.nexo.com.ua/%s?q=82' % i, safe='')
    for n in range(8):
        px = None if n == 0 else random.choice(PROX)
        try:
            r = curl_cffi.requests.get(u, impersonate='chrome', timeout=40, proxies={'http': px, 'https': px} if px else None)
        except Exception:
            continue
        if r.status_code == 200 and 'cbirSites' in r.text:
            urls, st = [], {}
            for m in re.finditer(r'data-state="([^"]*)"', r.text):
                s = html.unescape(m.group(1))
                if '"cbirSites"' in s: st = json.loads(s)['initialState']
            for s in (st.get('cbirSites') or {}).get('sites') or []:
                urls.append([(s.get('originalImage') or {}).get('url', ''), s.get('url', '')])
            for x in re.findall(r'img_url=([^&"\\]+)', html.unescape(r.text)):
                urls.append([urllib.parse.unquote(x), ''])
            json.dump(urls, open(f, 'w'), ensure_ascii=False); return 'ok'
        time.sleep(3 + random.random() * 4)
    return 'fail'

def get(u, out):
    # curl with a hard time limit: some hosts trickle data and hang a library request
    for px in (None, random.choice(PROX)):
        cmd = ['curl', '-sL', '--compressed', '-m', '15', '--max-filesize', '8000000', '--proto', '=http,https', '-A', UA, '-o', out + '.part', '-w', '%{http_code}']
        if px: cmd += ['-x', px]
        r = subprocess.run(cmd + ['--', u], capture_output=True)
        b = open(out + '.part', 'rb').read() if os.path.exists(out + '.part') else b''
        if r.returncode == 0 and r.stdout == b'200' and len(b) > 1000 and (b[:3] == b'\xff\xd8\xff' or b[:8] == b'\x89PNG\r\n\x1a\n' or b[8:12] == b'WEBP'):
            os.rename(out + '.part', out); return True
        if os.path.exists(out + '.part'): os.remove(out + '.part')
    return False

def candidates(i):
    urls = {}
    for k in [i] + ([twin[i]] if i in twin else []):
        f = OD + '/search/%s.json' % k
        if os.path.exists(f):
            for u, page in json.load(open(f)):
                if u.startswith('//'): u = 'https:' + u
                if u.startswith('http') and not any(s in u for s in SKIP): urls.setdefault(u, page)
    return list(urls.items())[:CAP]

if __name__ == '__main__':
    ids = [r[1] for r in ROWS]; ids += [twin[i] for i in ids if i in twin]
    with ThreadPoolExecutor(3) as ex: R = list(ex.map(search, ids))
    print('search', {k: R.count(k) for k in set(R)})
    jobs = []
    for r in [r for r in ROWS if ONLY is None or r[1] in ONLY]:
        i = r[1]; d = OD + '/cand/' + i; os.makedirs(d, exist_ok=True); U = candidates(i)
        names = {'%02d' % k: [u, page] for k, (u, page) in enumerate(U)}
        json.dump(names, open(d + '/urls.json', 'w'), indent=0)
        jobs += [(u, '%s/%s.img' % (d, n)) for n, (u, page) in names.items()]
    with ThreadPoolExecutor(8) as ex: ok = list(ex.map(lambda j: os.path.exists(j[1]) or get(*j), jobs, chunksize=1))
    print('candidates', len(jobs), 'downloaded', sum(ok))
