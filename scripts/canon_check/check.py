#!/usr/bin/env python3
"""Canonical check of typical pages. Usage: check.py <ls|prod> [out.tsv]
Prints status, html lang, number of canonical tags, canonical target, robots, and an OK/BAD verdict
against the expected target (SELF = the URL itself without query, or the given path)."""
import sys, re, subprocess
from concurrent.futures import ThreadPoolExecutor

site = sys.argv[1]
host, base = ('ls.radio-shop.com.ua', 'https://127.0.0.1:4443') if site == 'ls' else ('radio-shop.com.ua', 'https://127.0.0.1')
H = 'https://' + host
ACCEPT = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8'
UKP = 'avtomobilnyj-kompresor-zi-svitlodiodnoyu-lampoyu-12v-180vt-yato-yt-73460'
RUP = 'avtomobilnyj-kompressor-so-svetodiodnoj-lampoj-12v-180vt-yato-yt-73460'
# url, expected lang, expected canonical path (None = no canonical expected)
T = [
    ('/', 'uk', '/'), ('/uk', 'uk', '/'), ('/ru', 'ru', '/ru'),
    ('/uk/' + UKP, 'uk', '/uk/' + UKP), ('/' + RUP, 'ru', '/' + RUP),
    ('/uk/' + UKP + '?utm_source=x', 'uk', '/uk/' + UKP), ('/' + RUP + '?utm_source=x', 'ru', '/' + RUP),
    ('/uk/klyuchi', 'uk', '/uk/klyuchi'), ('/kljuchi', 'ru', '/kljuchi'),
    ('/uk/klyuchi?page=2', 'uk', '/uk/klyuchi?page=2'), ('/kljuchi?page=2', 'ru', '/kljuchi?page=2'),
    ('/uk/klyuchi?page=2&utm_source=x', 'uk', '/uk/klyuchi?page=2'),
    ('/uk/klyuchi?sort=p.price&order=ASC', 'uk', '/uk/klyuchi'), ('/uk/klyuchi?limit=100', 'uk', '/uk/klyuchi'),
    ('/uk/klyuchi/yato', 'uk', '/uk/klyuchi/yato'), ('/kljuchi/yato', 'ru', '/kljuchi/yato'),
    ('/uk/klyuchi?filter_ocfilter=m:17', 'uk', '/uk/klyuchi/yato'), ('/kljuchi?filter_ocfilter=m:17', 'ru', '/kljuchi/yato'),
    ('/uk/klyuchi/yato?page=2', 'uk', '/uk/klyuchi/yato?page=2'), ('/uk/klyuchi/yato?utm_source=x', 'uk', '/uk/klyuchi/yato'),
    ('/uk/klyuchi/yato/hoegert', 'uk', '/uk/klyuchi/yato/hoegert'), ('/uk/klyuchi/hoegert', 'uk', '/uk/klyuchi/hoegert'),
    ('/uk/about', 'uk', '/uk/about'), ('/about', 'ru', '/about'), ('/uk/about?x=1', 'uk', '/uk/about'),
    ('/uk/yato', 'uk', '/uk/yato'), ('/yato', 'ru', '/yato'),
    ('/uk/chym-korotke-zamykannya-vidriznyayetsya-vid-perevantazhennya', 'uk', '/uk/chym-korotke-zamykannya-vidriznyayetsya-vid-perevantazhennya'),
    ('/chem-korotkoe-zamykanie-otlichaetsya-ot-peregruzki', 'ru', '/chem-korotkoe-zamykanie-otlichaetsya-ot-peregruzki'),
]


def get(u):
    r = subprocess.run(['curl', '-sk', '--max-time', '60', '-H', 'Host: ' + host, '-H', 'Accept: ' + ACCEPT,
                        '-w', '\nHTTP=%{http_code} %{redirect_url}', base + u], capture_output=True).stdout.decode('utf8', 'replace')
    h, x = r.rsplit('\nHTTP=', 1)
    code, red = (x.split(' ', 1) + [''])[:2]
    head = h[:h.find('</head>')] if '</head>' in h else h
    can = re.findall(r'<link[^>]*href="([^"]*)"[^>]*rel="canonical"', head) + re.findall(r'<link[^>]*rel="canonical"[^>]*href="([^"]*)"', head)
    lang = (re.findall(r'<html[^>]*\blang="([^"]*)"', h) or ['?'])[0]
    rob = (re.findall(r'<meta name="robots" content="([^"]*)"', head) or [''])[0]
    return code, red.strip(), lang, can, rob


with ThreadPoolExecutor(4) as ex:
    R = list(ex.map(get, [t[0] for t in T]))
bad = 0
out = []
for (u, wl, wc), (code, red, lang, can, rob) in zip(T, R):
    got = [c.replace(H, '') or '/' for c in can]
    if code in ('301', '302'):
        ok = False; note = 'redirect ' + red
    else:
        ok = code == '200' and lang.startswith(wl) and (got == [wc] if wc else not got)
        note = ''
    bad += not ok
    line = '\t'.join(['OK ' if ok else 'BAD', code, lang, str(len(can)), ','.join(got) or '-', rob or '-', u, note])
    out.append(line); print(line)
print(site, 'failed:', bad, 'of', len(T))
if len(sys.argv) > 2:
    open(sys.argv[2], 'w').write('\n'.join(out) + '\n')
sys.exit(bad > 0)
