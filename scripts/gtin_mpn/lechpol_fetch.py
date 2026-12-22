#!/usr/bin/env python3
"""Fetch lechpol.pl product facts (name, brand, code, EAN) for Lechpol codes, in parallel over the project proxies.

Same search and page parsing as save/desc_rest_20261221/lechpol.py (search box -> exact code match -> product page).
Routes: RPROXY* of .env plus direct, THREADS threads each, every thread waits DELAY s between its requests.
Codes already saved in <out dir> are skipped, so the run can be repeated.

Usage: python3 -I lechpol_fetch.py <codes.txt> <out dir> [threads per route] [max codes] [routes, e.g. RPROXY1,direct]
"""
import html
import http.cookiejar
import json
import os
import queue
import re
import sys
import threading
import time
import urllib.parse
import urllib.request

DELAY = 6
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
ENV = open('/var/www/ls.radio-shop.com.ua/.env', encoding='utf-8').read()
ROUTES = {m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', ENV, re.M)}
ROUTES['direct'] = ''


def text(s):
    s = re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)
    t = html.unescape(re.sub(r'<br\s*/?>|</p>|</li>|</h\d>|</tr>', '\n', s))
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'[ \t\xa0]+', ' ', re.sub(r'\n\s*\n+', '\n', t)).strip()


class Client:
    def __init__(self, proxy):
        handlers = [urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())]
        if proxy:
            handlers.append(urllib.request.ProxyHandler({'http': proxy, 'https': proxy}))
        self.op = urllib.request.build_opener(*handlers)
        self.op.addheaders = [('User-Agent', UA)]

    def get(self, url, data=None):
        time.sleep(DELAY)
        body = urllib.parse.urlencode(data).encode() if data else None
        with self.op.open(url, data=body, timeout=40) as r:
            return r.read().decode('utf-8', 'replace')

    def page(self, url):
        p = self.get(url)
        g = lambda rx: (re.search(rx, p, re.S) or [None, ''])[1]
        return {'url': url, 'name_pl': text(g(r'<h1[^>]*>(.*?)</h1>')), 'brand': text(g(r'Marka:\s*</span>(.*?)</a>')),
                'code_page': text(g(r'Kod produktu:\s*</span>(.*?)</span>\s*</div>')),
                'ean': text(g(r'Kod EAN:\s*</span>(.*?)</span>\s*</div>'))}

    def lookup(self, k):
        rec = {'key': k, 'found': False}
        for q in dict.fromkeys((k, re.sub(r'[-_].*$', '', k))):
            s = self.get('https://www.lechpol.pl/pl/handleSearchbox', {'searchbox[query]': q})
            links = list(dict.fromkeys(re.findall(r'href="(/pl/product/\d+,[^"]+)"', s)))
            names = [json.loads('"%s"' % n) for n in re.findall(r'"item_name":"((?:[^"\\]|\\.)*)","item_id"', s)]
            exact = [i for i, n in enumerate(names) if n.upper().split(' ')[0] == k]
            if exact and len(links) > exact[0]:
                rec.update(self.page('https://www.lechpol.pl' + links[exact[0]]))
                rec['found'], rec['match'] = True, 'exact'
                return rec
            if q != k and len(names) == 1 and links:
                rec.update(self.page('https://www.lechpol.pl' + links[0]))
                rec['found'], rec['match'] = True, 'base-only'
                return rec
            if q != k:
                rec['candidates'] = names[:8]
        return rec


def main():
    codes_file, out = sys.argv[1], sys.argv[2]
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    if len(sys.argv) > 5:
        keep = set(sys.argv[5].split(','))
        for r in list(ROUTES):
            if r not in keep:
                del ROUTES[r]
    os.makedirs(out, exist_ok=True)
    codes = [c.strip() for c in open(codes_file, encoding='utf-8') if c.strip()]
    codes = [c for c in codes if not os.path.exists(os.path.join(out, c.replace('/', '_') + '.json'))]
    if limit:
        codes = codes[:limit]
    q = queue.Queue()
    for c in codes:
        q.put(c)
    stat, lock = {}, threading.Lock()
    t0 = time.time()

    def worker(route):
        cl = Client(ROUTES[route])
        fails = 0
        while fails < 3:
            try:
                k = q.get_nowait()
            except queue.Empty:
                return
            try:
                rec = cl.lookup(k)
                with open(os.path.join(out, k.replace('/', '_') + '.json'), 'w', encoding='utf-8') as h:
                    json.dump(rec, h, ensure_ascii=False, indent=1)
                key = route + (' found' if rec['found'] else ' none')
                fails = 0
            except Exception as e:
                q.put(k)
                fails += 1
                key = route + ' error ' + type(e).__name__
            with lock:
                stat[key] = stat.get(key, 0) + 1

    ws = [threading.Thread(target=worker, args=(r,)) for r in ROUTES for _ in range(threads)]
    for w in ws:
        w.start()
    for w in ws:
        w.join()
    print('codes', len(codes), 'left', q.qsize(), 'seconds', int(time.time() - t0))
    for k in sorted(stat):
        print(' ', k, stat[k])


if __name__ == '__main__':
    main()
