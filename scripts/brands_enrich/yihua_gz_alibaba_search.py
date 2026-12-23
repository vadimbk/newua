#!/usr/bin/env python3
"""Search the maker's Alibaba store per model code; save raw result pages, collect product URLs."""
import os, re, time, sys
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/alibaba-yihua'
Q = """1000A 1502DD 1505D 3005D 3010D 305D 305DA 603D 605D 813 830 840 850 852 852D 853A 853AA 853D 858D 860 862D 862DA
878 898D 900H 900M 902D 907 908D 926 927 928D 930 938 938D 939 946A 947 948 959D 960 982 992D 992DA 8858 9936 C210 C245
T12 black%20tips tips soldering%20iron heating%20element handle mat magnifier%20lamp 239L 708 728 tweezers screwdriver
desoldering%20pump suction%20pen separator kit SV016 SV011 201101 126 208B 208A QB17""".split()
s = requests.Session(impersonate='chrome')
seen = {}
for q in Q:
    f = os.path.join(D, 'search_' + re.sub(r'\W+', '_', q) + '.html')
    if not os.path.exists(f):
        r = s.get('https://gz-yh.en.alibaba.com/search/product?SearchText=' + q, timeout=60)
        if r.status_code != 200 or len(r.content) < 50000:
            print('bad', q, r.status_code, len(r.content))
            time.sleep(10)
            continue
        open(f, 'wb').write(r.content)
        time.sleep(3)
    h = open(f, errors='ignore').read()
    for u in re.findall(r'//www\.alibaba\.com/product-detail/[^"\s?&\\]+?\.html', h):
        seen.setdefault('https:' + u, q)
for n in ('home', 'productlist-1', 'productlist-2'):
    h = open(os.path.join(D, n + '.html'), errors='ignore').read()
    for u in re.findall(r'//www\.alibaba\.com/product-detail/[^"\s?&\\]+?\.html', h):
        seen.setdefault('https:' + u, n)
open(os.path.join(D, 'product_urls.txt'), 'w').write(''.join('%s\t%s\n' % kv for kv in seen.items()))
print(len(seen))
