import sys,re; sys.path.insert(0,'.')
from fb_lib import *
s=open(BASE+'/en.owon.com.cn/sitemap.xml',encoding='utf8').read()
us=[u for u in re.findall(r'<loc>([^<]*)',s) if 'productsdetail' in u]
r=fetch_many(us,6)
print(sum(1 for v in r.values() if v),len(us))
print([u for u,v in r.items() if not v])
