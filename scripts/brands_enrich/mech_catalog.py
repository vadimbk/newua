import re,html,glob,json
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/'
def tx(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
def load():
    urls=json.load(open(B+'mech_urls.json')); recs=[]
    for fn,u in urls.items():
        try: h=open(B+fn,encoding='utf8').read()
        except: continue
        t=re.search(r'<h1[^>]*>(.*?)</h1>',h,re.S)
        if not t: continue
        recs.append(dict(src='fixshop.eu' if 'fixshop' in fn else 'mobilesentrix.co.uk',title=tx(t.group(1)),raw='save/brands_20261222/src/'+fn,url=u,path=B+fn))
    return recs
if __name__=='__main__':
    for i,r in enumerate(load()): print(i,r['src'][:3],r['title'][:100])
