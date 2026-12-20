#!/usr/bin/env python3
"""Acceptance checks of the four shared-slug categories. Usage: cat_assert.py <ls|prod>"""
import sys, re, subprocess
from concurrent.futures import ThreadPoolExecutor
s = sys.argv[1]; host, base = ('ls.radio-shop.com.ua', 'https://127.0.0.1:4443') if s == 'ls' else ('radio-shop.com.ua', 'https://127.0.0.1')
A = '/uk/akumulyatornyj-instrument/'; H = 'https://' + host
T = [  # url, status, last breadcrumbs or redirect target, canonical suffix (None = not checked)
 ('/uk/nozhivky', '200', 'Столярно-слюсарний інструмент>Ножівки', '/uk/nozhivky'), ('/uk/nozhivky?page=2', '200', 'Столярно-слюсарний інструмент>Ножівки', None),
 ('/uk/zaryadni-prystroyi', '200', 'Елементи живлення>Зарядні пристрої', '/uk/zaryadni-prystroyi'), ('/uk/zaryadni-prystroyi?page=3', '200', 'Елементи живлення>Зарядні пристрої', None),
 (A + 'nozhivky', '200', 'Акумуляторний інструмент>Ножівки', A + 'nozhivky'), (A + 'zaryadni-prystroyi', '200', 'Акумуляторний інструмент>Зарядні пристрої', A + 'zaryadni-prystroyi'),
 ('/nozhovki', '200', 'Столярно-слесарный инструмент>Ножовки', '/nozhovki'), ('/akkum-nozhovki', '200', 'Аккумуляторный инструмент>Ножовки', '/akkum-nozhovki'),
 ('/zaryadnye-ustroystva', '200', 'Элементы питания>Зарядные устройства', '/zaryadnye-ustroystva'), ('/zarjadnye-ustrojstva', '200', 'Аккумуляторный инструмент>Зарядные устройства', '/zarjadnye-ustrojstva'),
 ('/uk/instrumenty/akumulyatornyj-instrument/nozhivky', '301', A + 'nozhivky', None), ('/uk/instrumenty/akumulyatornyj-instrument/zaryadni-prystroyi', '301', A + 'zaryadni-prystroyi', None),
 ('/uk/instrumenty/stolyarno-slyusarnyj-instrument/nozhivky', '301', '/uk/nozhivky', None), ('/uk/elementy-zhyvlennya/zaryadni-prystroyi', '301', '/uk/zaryadni-prystroyi', None),
 ('/uk/nozhivky/stanley-ru-ru', '200', 'Столярно-слюсарний інструмент>Ножівки', None), ('/nozhovki/makita-ru-ru', '302', '/nozhovki', None), ('/uk/nozhivky/makita-ru-ru', '302', '/uk/nozhivky', None), (A + 'nozhivky/makita-ru-ru', '200', 'Акумуляторний інструмент>Ножівки', None), (A + 'zaryadni-prystroyi/bosch-ru-ru', '200', 'Акумуляторний інструмент>Зарядні пристрої', None)]
def get(u): return subprocess.run(['curl', '-sk', '--max-time', '60', '-w', '\nHTTP=%{http_code} %{redirect_url}', '-H', 'Host: ' + host, base + u], capture_output=True).stdout.decode('utf8', 'replace')
with ThreadPoolExecutor(4) as ex: R = list(ex.map(get, [t[0] for t in T] + ['/uk/akumulyatornyj-instrument', '/uk/stolyarno-slyusarnyj-instrument']))
bad = 0
for (u, st, want, can), r in zip(T, R):
    h, x = r.rsplit('\nHTTP=', 1); code, red = (x.split(' ', 1) + [''])[:2]
    if st in ('301', '302'): ok = code == st and red.strip().replace(H, '').rstrip('/') == want; got = red
    else:
        b = h.find('BreadcrumbList'); n = re.findall(r'"name":\s*"([^"]+)"', h[b:b + 4000]); c = re.findall(r'<link[^>]*href="([^"]*)"[^>]*rel="canonical"|<link[^>]*rel="canonical"[^>]*href="([^"]*)"', h); c = [p or q for p, q in c]
        ok = code == st and want in '>'.join(n) and (can is None or not c or c[0] == H + can); got = '>'.join(n)[-70:] + ' ' + str(c[:1])
    bad += not ok; print('ok ' if ok else 'BAD', u, '|', got)
for p, want in ((R[-2], [A + 'nozhivky', A + 'zaryadni-prystroyi']), (R[-1], ['/uk/nozhivky'])):
    i = p.find('<h1'); miss = [w for w in want if 'href="%s%s"' % (H, w) not in p[i if i > 0 else 0:] and 'href="%s%s"' % (H, w) not in p]; bad += bool(miss); print('parent page links', 'ok' if not miss else 'MISSING %s' % miss)
print(s, 'failed checks:', bad); sys.exit(bad > 0)
