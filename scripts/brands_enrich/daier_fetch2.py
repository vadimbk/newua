import re, json, sys, os
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from daier_search import get, B
from concurrent.futures import ThreadPoolExecutor
E=json.load(open(B+'evelta/search_results.json')); R=json.load(open(B+'rcs/search_results.json'))
eu=set()
for m,l in E.items():
    for u,t in l: eu.add(u)
def ep(u): get(u, B+'evelta/p_'+u.rstrip('/').split('/')[-1]+'.html')
ru=set()
def norm(s): return re.sub(r'[^A-Z0-9]','',s.upper())
for m,l in R.items():
    if m in('Daier','клемма акумуляторна','USB гніздо'):
        for u,t in l: ru.add(u)
        continue
    nm=norm(m)
    for u,t in l:
        if nm in norm(t) or nm in norm(u): ru.add(u)
def rp(u): get('https://www.rcscomponents.kiev.ua'+u, B+'rcs/p_'+re.sub(r'[^A-Za-z0-9._-]','_',u.split('/')[-1]))
def ds(m):
    return get('https://www.rcscomponents.kiev.ua/datasheets/%s.pdf'%m, B+'rcs/ds_'+m.replace('/','_')+'.pdf')
import daier_models
models=sorted(set(c[4] for c in daier_models.cards() if c[4]))
with ThreadPoolExecutor(5) as ex:
    list(ex.map(ep,eu)); list(ex.map(rp,ru)); r=list(ex.map(ds,models))
print(len(eu),len(ru),sum(1 for b in r if b[:4]==b'%PDF'))
