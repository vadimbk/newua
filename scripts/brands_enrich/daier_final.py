import json, os, re, subprocess, sys
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from daier_compose import main, B
from daier_search import get
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
facts=main()
os.makedirs(B+'src/evelta/ds',exist_ok=True); os.makedirs(B+'src/rcs/ds',exist_ok=True)
# collect datasheet urls from parsed pages
ev={p['url']:p for p in json.load(open(B+'src/evelta/parsed.json'))}
rc={p['url']:p for p in json.load(open(B+'src/rcs/parsed.json'))}
jobs=[]
for pid,f in facts.items():
    u=f['url']; ds=None
    if 'evelta.com' in u and u in ev and ev[u]['ds']:
        r=ev[u]['ds'][0]; ds='https://evelta.com/content/datasheets/'+r.split('/')[-1]; loc=B+'src/evelta/ds/'+r.split('/')[-1]
    elif u in rc and rc[u]['ds']:
        r=rc[u]['ds'][0].lstrip('/'); ds='https://www.rcscomponents.kiev.ua/'+urllib.parse.quote(r,safe='/'); loc=B+'src/rcs/ds/'+os.path.basename(r)
    if ds: jobs.append((pid,ds,loc))
def dl(j):
    pid,url,loc=j
    if not (os.path.exists(loc) and os.path.getsize(loc)>200):
        import urllib.request
        try:
            b=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 Chrome/120'}),timeout=40).read(); open(loc,'wb').write(b)
        except Exception as e: return pid,url,loc,None
    return pid,url,loc,open(loc,'rb').read(5)==b'%PDF-'
done={}
with ThreadPoolExecutor(5) as ex:
    for pid,url,loc,ok in ex.map(dl,jobs):
        if ok:
            t=subprocess.run(['pdftotext','-layout',loc,'-'],capture_output=True,text=True).stdout
            facts[pid]['datasheet']={'url':url,'raw':loc.replace(B,''),'text':re.sub(r'[ \t]+',' ',t).strip()[:6000]}
        done[pid]=ok
print(len(jobs),sum(1 for v in done.values() if v))
json.dump(facts,open(B+'facts/Daier.json','w'),ensure_ascii=False,indent=1)
