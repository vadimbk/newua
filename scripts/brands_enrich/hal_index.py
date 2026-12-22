import re,glob,os,json
from txtlib import txt
D='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/www.halnziye.com/'
idx={}
for f in glob.glob(D+'*/*.html'):
    s=open(f,encoding='utf8',errors='replace').read()
    t=txt(s); L=[l.strip() for l in t.split('\n') if l.strip()]
    mm=[l for l in L if l.startswith('型号：')]
    if not mm: continue
    title=re.search(r'<title>(.*?)</title>',s,flags=re.S).group(1).split('-深圳')[0].strip()
    d={}
    for l in L:
        for k in ('型号','颜色','导热系数','包装','规格','尺寸','厚度'):
            if l.startswith(k+'：') and k not in d: d[k]=l.split('：',1)[1]
    idx[os.path.relpath(f,D)]=dict(title=title,**d)
json.dump(idx,open('/tmp/hal_idx.json','w'),ensure_ascii=False)
print(len(idx))
for k,v in sorted(idx.items()):
    if re.search(r'HY[-]?(910|P1|P15|P16|510|530|610|710|700|883|880|410|810|100)',v['title']+v.get('型号','')) : print(k,'|',v['title'][:55],'|',v.get('型号',''),'|',v.get('包装','')[:25],'|',v.get('导热系数',''))
