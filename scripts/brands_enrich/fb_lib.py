import os, hashlib, re, sys, time
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests as cr
BASE='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src'
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def path_for(url):
    u=urlparse(url); site=u.netloc
    p=u.path.strip('/') or 'index'
    if u.query: p+='_'+re.sub(r'[^A-Za-z0-9]+','_',u.query)
    p=re.sub(r'[^A-Za-z0-9._/-]+','_',p)
    if not os.path.splitext(p)[1] or len(os.path.splitext(p)[1])>6: p+='.html'
    return os.path.join(BASE,site,p)
def fetch(url, force=False):
    f=path_for(url)
    if os.path.exists(f) and os.path.getsize(f)>0 and not force: return f
    os.makedirs(os.path.dirname(f),exist_ok=True)
    try:
        r=cr.get(url,impersonate='chrome',timeout=40,headers={'Accept-Language':'en'})
    except Exception as e:
        return None
    if r.status_code!=200:
        open(f+'.err','w').write(str(r.status_code)); return None
    open(f,'wb').write(r.content); return f
def fetch_many(urls,n=6):
    with ThreadPoolExecutor(n) as ex:
        res=list(ex.map(lambda u:(u,fetch(u)),urls))
    return dict(res)

import subprocess
def fetch_curl(url, referer=None, force=False):
    """plain curl (needed for omo-oss-* hosts that reject curl_cffi)"""
    f=path_for(url)
    if os.path.exists(f) and os.path.getsize(f)>0 and not force: return f
    os.makedirs(os.path.dirname(f),exist_ok=True)
    cmd=['curl','-sS','-L','--max-time','120','-A',UA,'-o',f+'.part','-w','%{http_code}',url]
    if referer: cmd[1:1]=['-e',referer]
    try: code=subprocess.run(cmd,capture_output=True,text=True,timeout=130).stdout.strip()
    except Exception: return None
    if code=='200' and os.path.getsize(f+'.part')>0:
        os.rename(f+'.part',f); return f
    if os.path.exists(f+'.part'): os.remove(f+'.part')
    open(f+'.err','w').write(code); return None
def fetch_many_curl(urls,referer=None,n=6):
    with ThreadPoolExecutor(n) as ex:
        return dict(ex.map(lambda u:(u,fetch_curl(u,referer)),urls))
