#!/usr/bin/env python3
"""fetch_virok.py <work dir>: product pages of the supplier virok.com.ua for the codes of <work dir>/list_yato.tsv (pid, code, ...); codes with "\\" get "~" in the file name ->
<work dir>/virok/<code>_ua.html and _ru.html. Search /<lang>/catalogsearch/result/?q=<code>, the item whose "Код товару" equals the code.
3 threads, a pause between requests; restartable. Codes without an item go to virok/miss.tsv."""
import os, re, sys, threading, time, urllib.parse
from curl_cffi import requests
W = sys.argv[1]; D = W + '/virok'; os.makedirs(D, exist_ok=True)
L = [l.split('\t')[1].strip() for l in open(W + '/list_yato.tsv') if l.strip()]; lock = threading.Lock(); Q = list(L)
def item(t, c):
    for m in re.finditer(r'<li class="item[^"]*">(.*?)</li>\s*(?=<li class="item|</ul>)', t, re.S):
        b = m.group(1); s = re.search(r'sku-label">[^<]*</span>\s*([^<]+?)\s*</div>', b)
        if s and s.group(1).strip().upper() == c.upper():
            u = re.search(r'class="product-name"><a href="([^"]+)"', b); return u.group(1) if u else None
def run():
    s = requests.Session(impersonate='chrome')
    while True:
        with lock:
            if not Q: return
            c = Q.pop(0)
        ua = None   # the RU page has the URL of the UA page with /ru/: no second search
        for lg in ('ua', 'ru'):
            f = '%s/%s_%s.html' % (D, c.replace('\\', '~'), lg)
            if os.path.exists(f):
                if lg == 'ua': ua = re.search(r'<!-- URL (\S+) -->', open(f, encoding='utf-8').readline()); ua = ua and ua.group(1)
                continue
            try:
                if lg == 'ru' and ua: u = ua.replace('virok.com.ua/ua/', 'virok.com.ua/ru/', 1)
                else: r = s.get('https://virok.com.ua/%s/catalogsearch/result/?q=%s' % (lg, urllib.parse.quote(c, safe='')), timeout=40); u = item(r.text, c); time.sleep(1.5)
                if lg == 'ua': ua = u
                if not u:
                    with lock: open(D + '/miss.tsv', 'a').write('%s\t%s\n' % (c, lg))
                    continue
                p = s.get(u, timeout=40)
                if p.status_code == 404 and lg == 'ru' and ua:   # another RU slug: search after all
                    time.sleep(1.5); r = s.get('https://virok.com.ua/ru/catalogsearch/result/?q=%s' % urllib.parse.quote(c, safe=''), timeout=40); u = item(r.text, c)
                    if u: time.sleep(1.5); p = s.get(u, timeout=40)
                if p.status_code == 200: open(f, 'w', encoding='utf-8').write('<!-- URL %s -->\n' % u + p.text)
            except Exception as e:
                with lock: open(D + '/miss.tsv', 'a').write('%s\t%s\terror %s\n' % (c, lg, str(e)[:60]))
            time.sleep(1.5)
th = [threading.Thread(target=run) for _ in range(int(sys.argv[2]) if len(sys.argv) > 2 else 4)]
[t.start() for t in th]; [t.join() for t in th]
print('pages', len([f for f in os.listdir(D) if f.endswith('.html')]), 'of', 2 * len(L))
