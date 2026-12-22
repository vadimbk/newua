import re, os, sys, time, json, urllib.request, urllib.parse, html
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from daier_models import cards
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
def get(url, path, binary=False):
    if os.path.exists(path) and os.path.getsize(path)>200: return open(path,'rb').read()
    for i in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=40)
            b=r.read(); open(path,'wb').write(b); time.sleep(0.25); return b
        except urllib.error.HTTPError as e:
            if e.code in (404,403): return b''
            time.sleep(2)
        except Exception: time.sleep(2)
    return b''
def safe(m): return re.sub(r'[^A-Za-z0-9._-]','_',m)
models=sorted(set(c[4] for c in cards() if c[4]))
extra=['DS-211K','clamp','USB socket']  # keyword searches for cards without a model code
def ev(m):
    h=get('https://evelta.com/search.php?search_query='+urllib.parse.quote(m), B+'evelta/s_'+safe(m)+'.html').decode('utf8','replace')
    res=re.findall(r'<h4 class="card-title">\s*<a href="([^"]+)"[^>]*>([^<]*)</a>',h)
    return m,[(u,html.unescape(t).strip()) for u,t in res]
def rc(m):
    h=get('https://www.rcscomponents.kiev.ua/search?q='+urllib.parse.quote(m), B+'rcs/s_'+safe(m)+'.html').decode('utf8','replace')
    res=re.findall(r'<a[^>]+href="(/product/[^"]+)"[^>]*>([^<]{3,200})</a>',h)
    seen={};
    for u,t in res: seen.setdefault(u,html.unescape(t).strip())
    return m,list(seen.items())
with ThreadPoolExecutor(5) as ex:
    E=dict(ex.map(ev,models+['Daier clamp','Daier USB socket','Daier cigarette plug']))
    R=dict(ex.map(rc,models+['Daier','клемма акумуляторна','USB гніздо']))
json.dump(E,open(B+'evelta/search_results.json','w'),indent=0)
json.dump(R,open(B+'rcs/search_results.json','w'),indent=0)
print(sum(1 for v in E.values() if v), sum(1 for v in R.values() if v), len(models))
