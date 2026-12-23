#!/usr/bin/env python3
"""Refetch blocked (captcha) Alibaba product pages whose names match the arguments, through proxies from .env."""
import sys, json, time, itertools
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/alibaba-yihua/'
env = {}
for l in open('/var/www/ls.radio-shop.com.ua/.env'):
    if '=' in l and not l.startswith('#'):
        k, v = l.strip().split('=', 1); env[k] = v.strip('"\'')
px = [(k, v if '://' in v else 'http://' + v) for k, v in env.items()
      if k in ('PROXY', 'PROXY1', 'PROXY6', 'PROXY8', 'PROXY9', 'PROXYPL', 'PROXYUS01')]
pool = itertools.cycle(px)
A = json.load(open(D + 'parsed.json'))
todo = [k for k, v in A.items() if not v['title'] and any(x in k for x in sys.argv[1:])]
for k in todo:
    for _ in range(3):
        name, p = next(pool)
        try:
            r = requests.get(A[k]['url'], impersonate='chrome', timeout=40, proxies={'http': p, 'https': p})
        except Exception as e:
            print(name, type(e).__name__)
            continue
        if '"subject":' in r.text:
            open(D + 'products/' + k, 'wb').write(r.content)
            print('ok', k[:50], name)
            break
        print('blocked', name, k[:40])
        time.sleep(3)
    time.sleep(3)
