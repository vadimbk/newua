"""Slow retry of gsmserver pages that answered 429."""
import json, time, re
from mech_web_lib import *
S = BASE + '/src/'
done = json.load(open(S + 'mech_web_pages.json'))
u = f'https://gsmserver.com/sitemaps/sitemap-en-equipment.xml.gz'
urls = [x for x in re.findall(r'<loc>\s*([^<\s]+)', open(path_for(u, 'xml')).read()) if 'mechanic' in x.lower() and x not in done]
print('todo', len(urls), flush=True)
names = [None, 'PROXY1', 'PROXY6', 'PROXY8', 'PROXY9', 'PROXY', 'PROXYPL', 'PROXYUS01', 'PROXYUS02']
for n, url in enumerate(urls):
    s, t, p = get(url, timeout=30, order=[names[n % len(names)], names[(n + 3) % len(names)]])
    if s == 200:
        done[url] = p
    time.sleep(1)
json.dump(done, open(S + 'mech_web_pages.json', 'w'), indent=0)
print('total', len(done), 'left', sum(x not in done for x in urls))
