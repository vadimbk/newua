import re, os, sys, time, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
D='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/evelta/'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
def get(url, path):
    if os.path.exists(path) and os.path.getsize(path)>1000: return open(path,encoding='utf8',errors='replace').read()
    for i in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=40)
            b=r.read(); open(path,'wb').write(b); time.sleep(0.3); return b.decode('utf8','replace')
        except Exception as e: time.sleep(2)
    return ''
def lst(n):
    return get('https://evelta.com/daier/?page=%d'%n, D+'list_%d.html'%n)
with ThreadPoolExecutor(4) as ex: pages=list(ex.map(lst, range(1,17)))
items={}
for h in pages:
    for m in re.finditer(r'card-text--sku">SKU: ([^<]*)</p>.*?<h4 class="card-title">\s*<a href="([^"]+)"[^>]*>([^<]*)</a>', h, re.S):
        items[m.group(2)]=(m.group(1).strip(), m.group(3).strip())
print(len(items))
json.dump(items, open(D+'index.json','w'), indent=0)
def prod(u):
    slug=u.rstrip('/').split('/')[-1]
    return get(u, D+'p_'+slug+'.html')
with ThreadPoolExecutor(4) as ex: r=list(ex.map(prod, items))
print(sum(1 for x in r if x))
