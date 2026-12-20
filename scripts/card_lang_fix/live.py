#!/usr/bin/env python3
"""Fetch a sample of changed cards and compare the page h1 and description text with data/out.json. Usage: live.py <site> <base> <host> <n>"""
import json, sys, re, html, subprocess, random
from lang import *
site, base, host, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
import os
O = json.load(open(D + os.environ.get('LIVE_FILE', 'out.json'))); cfg = '/var/www/%sradio-shop.com.ua/html/config.php' % ('ls.' if site == 'ls' else '')
dump = D + 'all_prod.jsonl'  # enabled products; without a dump every card of the json is checked
on = {l.split('"i":"')[1].split('"')[0] for l in open(dump) if '"s":"1"' in l[:60]} if os.path.exists(dump) else {k.split('/')[0] for k in O}
import os
rep = D + 'rep_%s.txt' % site  # fields the writer skipped on purpose are not expected on the page
for k, f in re.findall(r'^  skip (\S+) (\w+) ', open(rep).read(), re.M) if os.path.exists(rep) else []:
    O.get(k, {}).pop(f, None)
ks = [k for k in O if k.split('/')[0] in on]; random.seed(7); ks = random.sample(ks, min(n, len(ks)))
php = 'require "/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php";$db=blog_db($argv[1]);$db->query("SET SESSION TRANSACTION READ ONLY");foreach(array_slice($argv,2) as $k){[$p,$l]=explode("/",$k);$r=$db->query("select keyword from oc_seo_url where query=\'product_id=".(int)$p."\' and language_id=".(int)$l)->fetch_row();echo $k,"\\t",($l==3?"/uk/":"/").($r[0]??""),"\\n";}'
paths = dict(l.split('\t') for l in subprocess.run(['/usr/local/lsws/lsphp74/bin/php', '-r', php, '--', cfg] + ks, capture_output=True, text=True).stdout.splitlines())
nz = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace('\u00a0', ' ')).strip()
ok = 0
for k in ks:
    from urllib.parse import quote
    h = subprocess.run(['curl', '-skL', '--max-time', '30', '-H', 'Host: ' + host, base + quote(paths[k])], capture_output=True).stdout.decode('utf8', 'replace'); pg = nz(h); e = []
    if 'name' in O[k] and nz(O[k]['name']['new']) not in pg: e.append('name')
    if 'description' in O[k]:
        w = [x for x in (nz(x) for x in re.split(r'</?(?:p|li|td|tr|h\d|ul|table|br|div)\b[^>]*>', O[k]['description']['new'])) if len(x) > 25][:6]
        if any(x not in pg for x in w): e.append('description')
    if e: print('BAD', k, paths[k], e, len(h))
    else: ok += 1
print(site, 'live ok', ok, 'of', len(ks))
