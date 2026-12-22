import re, json, sys, os
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from daier_models import cards
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/'
ev=json.load(open(B+'evelta/parsed.json')); rc=json.load(open(B+'rcs/parsed.json'))
def rx(m): return re.compile(r'(?<![A-Z0-9])'+re.escape(m.upper()).replace(r'\-',r'[-\s]?')+r'(?![A-Z0-9]|-[A-Z0-9]|\.\d)')
out={}
for pid,upc,q,name,m in cards():
    if not m: continue
    r=rx(m); hits=[]
    for p in ev:
        t=(p['title']+' | '+p['mpn']+' | '+p['sku']).upper()
        if r.search(t): hits.append(('ev',p['url'],p['title'],p['mpn'],p['brand']))
    for p in rc:
        t=(p['title']+' '+p['url']).upper()
        if r.search(t): hits.append(('rcs',p['url'],p['title'],'',p['brand']))
    out[pid]=hits
json.dump(out,open(B+'daier_candidates.json','w'),indent=0,ensure_ascii=False)
L=[]
for pid,upc,q,name,m in cards():
    h=out.get(pid,[])
    L.append('%s %s | %s'%(pid,m,name[:60])+''.join('\n    %s %s | %s | mpn=%s | %s'%x for x in h[:8]))
open('/tmp/claude-33/s/325420260243/scratchpad/cand.txt','w').write('\n'.join(L))
print(sum(1 for v in out.values() if v),len(out))
