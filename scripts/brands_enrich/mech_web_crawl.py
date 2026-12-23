"""Fetch every Mechanic product page of the dealer sitemaps (cached, parallel)."""
import re, gzip, json
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
from mech_web_lib import *

def locs(url):
    s, t, p = get(url)
    return re.findall(r'<loc>\s*([^<\s]+)', t)

urls = [u for u in locs('https://akinfotools.com/sitemap-products-1.xml') if 'mechanic' in u.lower()]
urls += [u for u in locs('https://www.gotronik.pl/sitemap.xml') if 'mechanic' in u.lower() and '-p-' in u]
for part in ('equipment', 'general', 'cables-and-adapters'):
    u = f'https://gsmserver.com/sitemaps/sitemap-en-{part}.xml.gz'
    p = path_for(u, 'xml')
    if not os.path.exists(p):
        r = requests.get(u, impersonate='chrome', timeout=60)
        if r.status_code != 200:
            print('gs', part, r.status_code); continue
        data = r.content
        if data[:2] == b'\x1f\x8b':
            data = gzip.decompress(data)
        open(p, 'wb').write(data)
    found = [x for x in re.findall(r'<loc>\s*([^<\s]+)', open(p).read()) if 'mechanic' in x.lower()]
    print('gsmserver', part, len(found))
    urls += found
urls = list(dict.fromkeys(urls))
print('urls', len(urls), flush=True)
done, bad = {}, {}
def f(u):
    s, t, p = get(u, timeout=30, order=[None, 'PROXY1', 'PROXY6'])
    (done if s == 200 else bad)[u] = p if s == 200 else s
with ThreadPoolExecutor(10) as ex:
    list(ex.map(f, urls))
json.dump(done, open(BASE + '/src/mech_web_pages.json', 'w'), indent=0)
print('ok', len(done), 'bad', len(bad), list(bad.items())[:5])
