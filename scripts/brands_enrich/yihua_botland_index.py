import re,html,json,os,sys
from curl_cffi import requests
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/botland/'
idx={}
for q in ['yihua']:
    p=1
    while p<60:
        f=B+'s_%s_p%d.html'%(q,p)
        if not os.path.exists(f):
            r=requests.get('https://botland.store/search',params={'s':q,'page':p},impersonate='chrome',timeout=40)
            open(f,'w',encoding='utf8').write(r.text)
        h=open(f,encoding='utf8').read()
        arts=re.findall(r'<article[^>]*data-id-product="(\d+)".*?</article>',h,re.S)
        got=0
        for m in re.finditer(r'<article[^>]*data-id-product="(\d+)".*?</article>',h,re.S):
            a=m.group(0); u=re.search(r'href="([^"]+\.html)"',a)
            if u: idx[m.group(1)]=u.group(1); got+=1
        print(q,p,got,flush=True)
        if got==0: break
        p+=1
json.dump(idx,open(B+'index.json','w'),indent=0)
print(len(idx))
