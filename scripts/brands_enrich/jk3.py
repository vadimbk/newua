import sys; sys.path.insert(0,'.')
from fb_lib import *
for u in ['https://www.jakemy.com/product/jm-ct1-6-inches-series/','https://www.jakemy.com/product/jm-ct1-8-inches-series/']:
    print(u,fetch(u))
