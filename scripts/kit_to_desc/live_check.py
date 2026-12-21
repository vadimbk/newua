#!/usr/bin/env python3
"""live_check.py <work dir> <config.php> <host> <port> [cards, 60]: pages RU and UK: 200, language, the purpose paragraph and the kit list as in content.json, no such attribute row."""
import glob, html, json, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, CFG, HOST, PORT = sys.argv[1:5]; N = int(sys.argv[5]) if len(sys.argv) > 5 else 60; C = json.load(open(W + '/content.json')); D = json.load(open(glob.glob(W + '/dump_*_0.json')[0]))
random.seed(21); by = {}
for p in C: by.setdefault(D[p]['brand'], []).append(p)
ids = [p for b in sorted(by) for p in random.sample(by[b], min(len(by[b]), max(3, N * len(by[b]) // len(C))))]
php = "require '%s';$m=new mysqli(DB_HOSTNAME,DB_USERNAME,DB_PASSWORD,DB_DATABASE,(int)DB_PORT);$r=$m->query(\"SELECT SUBSTR(query,12),language_id,keyword FROM oc_seo_url WHERE store_id=0 AND query IN ('product_id=%s')\");while($x=$r->fetch_row())echo implode(\"\\t\",$x),\"\\n\";" % (CFG, "','product_id=".join(ids))
U = {}
for l in subprocess.run(['/usr/local/lsws/lsphp74/bin/php', '-r', php], capture_output=True, text=True).stdout.splitlines(): p, l, k = l.split('\t'); U[p, l] = k
n = lambda s: re.sub(r'\s+', '', html.unescape(html.unescape(re.sub(r'<[^>]+>', '', s))))
def go(x):
    p, l = x; r = subprocess.run(['curl', '-sk', '--compressed', '-m', '60', '-w', '\n%{http_code}', '--resolve', '%s:%s:127.0.0.1' % (HOST, PORT), '-H', 'Host: ' + HOST, '-H', 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'https://%s:%s/%s%s' % (HOST, PORT, 'uk/' if l == '3' else '', U[x])], capture_output=True, text=True, errors='replace').stdout
    e = [] if r[-3:] == '200' else ['code ' + r[-3:]]; t = n(r)
    if re.findall(r'<html[^>]* lang="(\w+)', r)[:1] != [{'2': 'ru', '3': 'uk'}[l]]: e.append('language')
    for h in ({'2': 'Назначение', '3': 'Призначення'}[l], {'2': 'Комплектация', '3': 'Комплектація'}[l]):
        for b in re.findall(r'<h[23]>%s</h[23]>\n(<p>.*?</p>|<ul>.*?</ul>)' % h, C[p]['desc'][l], re.S):
            if n(b) not in t: e.append('no block ' + h)
        if re.search(r'<td[^>]*>\s*(?:<[^>]+>\s*)*%s\s*(?:<[^>]+>\s*)*</td>' % h, r): e.append('attribute row ' + h)
    if re.search(r'(?:Warning|Notice|Fatal error)</b>', r): e.append('php message')
    return p, l, U[x], e
with ThreadPoolExecutor(6) as ex: R = list(ex.map(go, [(p, l) for p in ids for l in '23' if (p, l) in U]))
b = [r for r in R if r[3]]; print(len(R), 'pages, bad', len(b)); print(*b[:15], sep='\n')
