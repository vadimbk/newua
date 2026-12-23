#!/usr/bin/env python3
"""Fetch hotline HandsKit product pages found on the saved brand page and print their titles."""
import glob, re, html
from concurrent.futures import ThreadPoolExecutor
from hk_web_fetch import get, SRC
s = open(glob.glob(SRC + 'hotline/hotline_ua_ua_brands*')[0]).read()
urls = sorted(set(re.findall(r'/ua/[a-z0-9-]+/handskit-[a-z0-9-]+/', s)))
with ThreadPoolExecutor(3) as ex:
    for u, st, f in ex.map(lambda u: get('hotline', 'https://hotline.ua' + u), urls):
        t = open(f).read() if f else ''
        m = re.search(r'<title>(.*?)</title>', t, re.S)
        print(st, u, html.unescape(m.group(1))[:90] if m else '')
