import sys; sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from fb_lib import *
codes='op13 6124 z15 op05 t8-11 ct1-2 x4 z09 z17 z16 z12 p01 op07 6091 6092a 6098 op16 op11 8101 8117 8125 8127 8132 8159 t10-11'.split()
urls=[]
for c in codes:
    urls+=['https://www.jakemy.com/product/jm-%s/'%c]
r=fetch_many(urls)
for u,f in r.items(): print(u,f)
