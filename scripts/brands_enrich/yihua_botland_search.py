import re,os,json,time,sys
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from yihua_keys import keys
from curl_cffi import requests
from concurrent.futures import ThreadPoolExecutor
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/botland/'
ks=sorted({k for k in keys.values() if k and not k.startswith('Black')})
def go(k):
    fn=B+'q_'+re.sub(r'[^A-Za-z0-9+]','_',k)+'.html'
    if not os.path.exists(fn):
        try:
            r=requests.get('https://botland.store/search',params={'s':'yihua '+k},impersonate='chrome',timeout=40)
            open(fn,'w',encoding='utf8').write(r.text); time.sleep(1)
        except Exception as e: print(k,e); return
ThreadPoolExecutor(3).map(go,ks); 
