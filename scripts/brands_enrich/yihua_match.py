import re,json,sys
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from yihua_catalog import load
from yihua_keys import keys
ms=json.load(open('/tmp/claude-33/s/325420260243/scratchpad/ymodels.json'))
recs=load()
def pat(k):
    parts=re.split(r'[-\s_]+',k)
    return re.compile(r'(?<![A-Za-z0-9+])'+r'[-\s_]?'.join(re.escape(p) for p in parts)+r'(?![A-Za-z0-9+\-]|\s?[-]\s?[IVX])',re.I)
res={}
for pid,ks in keys.items():
    if not ks: continue
    k=ks[0]; c=[]
    for i,r in enumerate(recs):
        hay=r['title']+' '+r['extra']+' '+r['url'].split('/')[-1].replace('_',' ')
        if any(pat(x).search(hay) for x in ks): c.append(i)
    res[pid]=c
    print(pid,'%-14s'%k,'|',ms[pid][:40])
    for i in c: print('     ',recs[i]['src'][:4],recs[i]['title'][:85],'|',recs[i]['ean'])
json.dump(res,open('/tmp/claude-33/s/325420260243/scratchpad/ycand.json','w'))
