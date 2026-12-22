#!/usr/bin/env python3
"""live_check.py <work dir> <config.php> <host> <port> [--ids=pid,..]: live pages RU and UK of the written cards (build/content.json):
200, page language, the first sentence of the text, the purpose paragraph and the kit list are on the page, no kit or purpose row in the
attribute table, the main photo is in the page, no PHP messages. Asks with text/html in Accept (an image-only Accept caches the RU page under /uk/).
Prints the public links (without the port) of the checked pages."""
import html, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, CFG, HOST, PORT = sys.argv[1:5]; OPT = {a[2:].split('=')[0]: a.split('=', 1)[1] for a in sys.argv[5:] if a[:2] == '--'}
C = json.load(open(W + '/build/content.json')); ids = OPT['ids'].split(',') if 'ids' in OPT else list(C)
php = "require '%s';$m=new mysqli(DB_HOSTNAME,DB_USERNAME,DB_PASSWORD,DB_DATABASE,(int)DB_PORT);$r=$m->query(\"SELECT SUBSTR(query,12),language_id,keyword FROM oc_seo_url WHERE store_id=0 AND query IN ('product_id=%s')\");while($x=$r->fetch_row())echo implode(\"\\t\",$x),\"\\n\";" % (CFG, "','product_id=".join(ids))
U = {}
for l in subprocess.run(['/usr/local/lsws/lsphp74/bin/php', '-r', php], capture_output=True, text=True).stdout.splitlines(): p, l, k = l.split('\t'); U[p, l] = k
n = lambda s: re.sub(r'\s+', '', html.unescape(html.unescape(re.sub(r'<[^>]+>', '', s))))
url = lambda p, l: 'https://%s:%s/%s%s' % (HOST, PORT, 'uk/' if l == '3' else '', U[p, l])


def go(x):
    p, l = x; r = subprocess.run(['curl', '-sk', '--compressed', '-m', '60', '-w', '\n%{http_code}', '--resolve', '%s:%s:127.0.0.1' % (HOST, PORT), '-H', 'Host: ' + HOST,
                                  '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', url(p, l)], capture_output=True, text=True, errors='replace').stdout
    e = [] if r[-3:] == '200' else ['code ' + r[-3:]]; t = n(r); d = C[p]['desc'][l]
    if re.findall(r'<html[^>]* lang="(\w+)', r)[:1] != [{'2': 'ru', '3': 'uk'}[l]]: e.append('language')
    first = re.search(r'<p>(.*?)</p>', d, re.S)
    if first and n(first[1])[:80] not in t: e.append('text not on the page')
    for h in ({'2': 'Назначение', '3': 'Призначення'}[l], {'2': 'Комплектация', '3': 'Комплектація'}[l]):
        for b in re.findall(r'<h[23]>%s</h[23]>\n(<p>.*?</p>|<ul>.*?</ul>)' % h, d, re.S):
            if n(b) not in t: e.append('no block ' + h)
        if re.search(r'<td[^>]*>\s*(?:<[^>]+>\s*)*%s\s*(?:<[^>]+>\s*)*</td>' % h, r): e.append('attribute row ' + h)
    if C[p]['main'] and re.sub(r'\.jpg$', '', C[p]['main'].rsplit('/', 1)[1]) not in r: e.append('main photo not in the page')
    if re.search(r'(?:Warning|Notice|Fatal error)</b>', r): e.append('php message')
    return p, l, url(p, l).replace(':%s/' % PORT, '/', 1), e            # links for people: no port (4443 is for requests from this server only)


with ThreadPoolExecutor(6) as ex: R = list(ex.map(go, [(p, l) for p in ids for l in '23' if (p, l) in U]))
b = [r for r in R if r[3]]; print(len(R), 'pages, bad', len(b))
for r in R: print(r[0], {'2': 'RU', '3': 'UK'}[r[1]], r[2], ' '.join(r[3]) or 'ok')
