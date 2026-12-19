#!/usr/bin/env python3
"""check_article.py NNN - post-write check of an article on ls and prod, RU and UK, one line per page.

Checks: HTTP 200, title/description equal deploy json, a new-text marker present, no googleusercontent,
images of new_X.html 200, new products (by model) present, old products (prod/dump.txt) absent,
empty UK alt count. Prints STALE when the page body is old -> purge LSCache.
Usage: python3 check_article.py 202
"""
import sys, os, re, json, html, subprocess

W = os.path.dirname(os.path.abspath(__file__))
PHP = '/usr/local/lsws/lsphp74/bin/php'
SITES = {'ls': ('ls.radio-shop.com.ua', 4443), 'prod': ('radio-shop.com.ua', 443)}
aid = sys.argv[1]
A = os.path.join(W, 'a' + aid)
dep = json.load(open(os.path.join(A, f'deploy_{aid}.json')))


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def txt(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()


# slugs from prod dump: "slug <lang> /<keyword>"
slugs = dict(re.findall(r'^slug (\d) (/\S+)', open(os.path.join(A, 'prod', 'dump.txt')).read(), re.M))
old_ids = re.findall(r'^\s+(\d+) st=', open(os.path.join(A, 'prod', 'dump.txt')).read(), re.M)
new_ids = [str(x) for x in dep.get('block', []) + dep.get('related', [])]
ids = sorted(set(old_ids + new_ids))
models = {}
if ids:
    php = ("<?php require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';"
           "$db=blog_db('/var/www/radio-shop.com.ua/html/config.php');"
           "$r=$db->query('select product_id,model from oc_product where product_id in (" + ','.join(ids) + ")');"
           "while($x=$r->fetch_row()) echo $x[0],\"\\t\",$x[1],\"\\n\";")
    pf = os.path.join(A, 'out', 'models.php')
    open(pf, 'w').write(php)
    models = dict(l.split('\t', 1) for l in run([PHP, pf]).splitlines() if '\t' in l)
gone = [i for i in old_ids if i not in new_ids and models.get(i)]

for lang, pref in (('2', ''), ('3', '')):
    f = dep['langs'][lang]
    new = open(f['description_file']).read()
    cur = txt(open(os.path.join(A, 'ls', f'cur_{lang}.html')).read())
    # marker: first sentence of the new text (40+ chars) absent from the old one
    marker = next((s for s in re.split(r'(?<=[.!?:])\s+', txt(new)) if len(s) > 40 and s not in cur), '')[:60]
    imgs = sorted(set(re.findall(r'src="([^"]+)"', new)))
    for site, (host, port) in SITES.items():
        u = ('/uk' if lang == '3' else '') + slugs.get(lang, '')
        out = os.path.join(A, 'out', f'chk_{site}_{lang}.html')
        code = run(['curl', '-sk', '-o', out, '-w', '%{http_code}', '-H', f'Host: {host}',
                    f'https://127.0.0.1:{port}{u}']).strip()
        p = open(out, errors='ignore').read()
        pt = html.unescape(p)
        res = [f'{site} {lang} {code} {u}']
        t = re.search(r'<title>(.*?)</title>', pt, re.S)
        res.append('title ok' if t and t.group(1).strip() == f['meta_title'] else 'TITLE DIFF')
        res.append('desc ok' if f'content="{f["meta_description"]}"' in pt else 'DESC DIFF')
        res.append('text ok' if marker and marker in txt(p) else 'STALE/NO MARKER')
        if 'googleusercontent' in p:
            res.append('GOOGLEUSERCONTENT')
        bad = [i for i in imgs if run(['curl', '-sk', '-o', '/dev/null', '-w', '%{http_code}', '-H', f'Host: {host}',
                                       f'https://127.0.0.1:{port}' + re.sub(r'^https?://[^/]+', '', i)]).strip() != '200']
        res.append(f'img {len(imgs) - len(bad)}/{len(imgs)}' + (f' BAD {bad[:3]}' if bad else ''))
        miss = [i for i in new_ids if models.get(i) and models[i] not in pt]
        left = [i for i in gone if models[i] in pt]
        res.append('products ok' if not miss and not left else f'MISSING {miss} OLD LEFT {left}')
        if lang == '3':
            res.append('empty alt %d' % new.count('alt=""'))
        print(' | '.join(res))
