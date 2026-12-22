import sys,re; sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from fb_lib import *
us=['https://www.rcscomponents.kiev.ua/datasheets/Amas-cat1.pdf','https://www.china-amass.com/','https://www.china-amass.com/download/']
for u in us: print(u,fetch(u))
