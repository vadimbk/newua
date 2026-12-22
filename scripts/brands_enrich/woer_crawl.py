import re, os, time, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
D='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/woer/'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
def get(url,path):
    if os.path.exists(path) and os.path.getsize(path)>1000: return open(path,'rb').read()
    for i in range(3):
        try:
            b=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=40).read(); open(path,'wb').write(b); time.sleep(0.3); return b
        except Exception: time.sleep(2)
    return b''
cats=['1002','1003','1004','1012','1018','1114','1115','1143','1147','1157','1169']
def cat(c): return get('https://en.woer.com/product/'+c, D+'cat_%s.html'%c).decode('utf8','replace')
with ThreadPoolExecutor(4) as ex: pages=list(ex.map(cat,cats))
series=set()
for h in pages: series|=set(re.findall(r'href="(/product/\d+/\d+)"',h))
print(len(series))
def ser(u): return get('https://en.woer.com'+u, D+'s_'+u.strip('/').replace('/','_')+'.html')
with ThreadPoolExecutor(4) as ex: r=list(ex.map(ser,sorted(series)))
print(sum(1 for x in r if x))
json.dump(sorted(series),open(D+'series.json','w'))
