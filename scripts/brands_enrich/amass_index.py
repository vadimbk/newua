import re,glob,os,json
from txtlib import txt
D='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/www.china-amass.com/'
idx={}
for f in glob.glob(D+'*/*.html'):
    s=open(f,encoding='utf8',errors='replace').read()
    t=txt(s); L=[l.strip() for l in t.split('\n')]
    m=[l for l in L if l.startswith('产品型号')]
    model=m[0].split('：',1)[-1] if m else ''
    i=L.index(m[0]) if m else 0
    name=L[i+1] if m else ''
    idx[os.path.relpath(f,D)]=dict(model=model,name=name,title=re.search(r'<title>(.*?)</title>',s,flags=re.S).group(1).strip())
json.dump(idx,open('/tmp/amass_idx.json','w'),ensure_ascii=False)
for k,v in sorted(idx.items(),key=lambda x:(x[0].split('/')[0],int(re.search(r'\d+',x[0]).group()))): print(k,'|',v['model'],'|',v['name'][:40])
