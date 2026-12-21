#!/usr/bin/env python3
"""live_check.py: 50 UNI-T cards of prod, RU and UK, with and without webp: text, attributes, photos and page language as in plan_to_radioshop.json.
Always send text/html in Accept: with an image-only Accept the language module skips /uk/ and LSCache then keeps the Russian page there."""
import json,subprocess,random,re,html
from concurrent.futures import ThreadPoolExecutor
D='/var/www/ls.radio-shop.com.ua/save/unit_20261221/prod/'; P=json.load(open(D+'plan_to_radioshop.json'))['cards'];S=json.load(open(D+'slugs.json'));random.seed(8)
ids=[p for p in ['7793046','7806867','72','7788865','148'] if p in S]+random.sample([p for p in S if p in P],45); norm=lambda s:re.sub(r'\s+','',html.unescape(re.sub(r'<[^>]+>','',html.unescape(s))))
def go(x):
    p,l,w=x; u='https://radio-shop.com.ua/'+('uk/' if l=='3' else '')+S[p][l]; a=P[p]['after']
    r=subprocess.run(['curl','-sk','--compressed','-m','40','--resolve','radio-shop.com.ua:443:127.0.0.1','-w','\n%{http_code}','-H','Accept: text/html,application/xhtml+xml,application/xml;q=0.9,'+('image/avif,image/webp,' if w else '')+'*/*;q=0.8',u],capture_output=True,text=True,errors='replace').stdout; t=norm(re.sub(r'<script.*?</script>','',r,flags=re.S)); miss=[]
    for i in [a['image']]+[y[1] for y in a['images']]:
        n=re.sub(r'\.\w+$','',html.unescape(i)).split('/')[-1]
        if 'uni-t/' in i and n not in r: miss.append(n)
    if norm(a['desc'][l])[:200] not in t: miss.append('TEXT')
    lang=re.findall(r'<html dir="ltr" lang="(\w+)">',r); miss+=[] if lang==[{'2':'ru','3':'uk'}[l]] else [f'LANG {lang}']
    k=[1 for v in (a['attrs'].values() if a['attrs'] else []) if norm(v[l]) not in t]
    if k: miss.append(f'{len(k)} attrs')
    return u,r[-3:],miss,'warn' if re.search(r'(Warning|Notice|Fatal error)</b>',r) else ''
J=[(p,l,w) for p in ids for l in S[p] if l in '23' for w in (0,1)]
with ThreadPoolExecutor(6) as ex: R=list(ex.map(go,J))
b=[r for r in R if r[1]!='200' or r[2] or r[3]]; print(len(R),'page loads, bad',len(b)); print(*b[:12],sep='\n')
