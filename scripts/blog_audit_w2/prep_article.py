#!/usr/bin/env python3
"""prep_article.py NNN - one-shot article preparation for the blog audit.

Does in one run (prints a summary under ~6 KB):
  - mkdir aNNN/{ls,prod,src,out,uk_checked}
  - dump ls + prod (a118/dump.php), html2txt, ls-vs-prod text compare (STOP if prod text is longer or a dump is empty)
  - xlsx wave-1 rows (sheet2 views/verdict, sheet3 findings, cut)
  - verify_w1 rows (vw1/result.tsv)
  - links + images of ls/cur_2.html and cur_3.html: HTTP status on both sites, prints only non-200
  - in-stock prod candidates from categories linked in the article -> aNNN/cand.txt (not printed;
    feed it to shortlist.sh)
Usage: python3 prep_article.py 202
"""
import sys, os, re, html, subprocess, zipfile, collections

W = os.path.dirname(os.path.abspath(__file__))
PHP = '/usr/local/lsws/lsphp74/bin/php'
SITES = {'ls': ('/var/www/ls.radio-shop.com.ua/html/config.php', 'ls.radio-shop.com.ua', 4443),
         'prod': ('/var/www/radio-shop.com.ua/html/config.php', 'radio-shop.com.ua', 443)}
XLSX = '/var/www/ls.radio-shop.com.ua/save/reports/blog_audit_wave1_20261217.xlsx'

aid = sys.argv[1]
A = os.path.join(W, 'a' + aid)
for d in ('ls', 'prod', 'src', 'out', 'uk_checked'):
    os.makedirs(os.path.join(A, d), exist_ok=True)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout


def cut(s, n):
    s = re.sub(r'\s+', ' ', s or '').strip()
    return s if len(s) <= n else s[:n] + '...'


def html2txt(t):
    # vt.py was lost in the 2026-12-18 reboot -> the compare printed "same text (0 lines)" for 16 articles
    t = re.sub(r'<(br|/p|/h\d|/li|/tr|/td|/div)[^>]*>', '\n', t, flags=re.I)
    return html.unescape(re.sub(r'<[^>]+>', ' ', t))


# 1. dumps
for site, (cfg, host, port) in SITES.items():
    out = run([PHP, os.path.join(W, 'a118/dump.php'), cfg, os.path.join(A, site), aid])
    open(os.path.join(A, site, 'dump.txt'), 'w').write(out)
    for l in ('2', '3'):
        f = os.path.join(A, site, f'cur_{l}.html')
        if os.path.exists(f):
            open(f[:-5] + '.txt', 'w').write(html2txt(open(f).read()))
print('== prod dump (meta, slugs, blocks)')
print('\n'.join(cut(x, 120) for x in open(os.path.join(A, 'prod', 'dump.txt')).read().splitlines()))


def norm(t):
    t = t.replace(chr(0x2014), '-').replace(chr(0x2013), '-').replace(chr(0xab), '"').replace(chr(0xbb), '"')
    t = t.replace(chr(0x2019), "'").replace(chr(0xa0), ' ').replace(chr(0x201c), '"').replace(chr(0x201d), '"')
    return [re.sub(r'\s+', ' ', x).strip() for x in t.splitlines() if x.strip()]


for l in ('2', '3'):
    try:
        a = norm(open(os.path.join(A, 'ls', f'cur_{l}.txt')).read())
        b = norm(open(os.path.join(A, 'prod', f'cur_{l}.txt')).read())
        if not a or not b:
            print(f'!! STOP: empty text dump for lang {l} (ls {len(a)} lines, prod {len(b)}) - compare is blind')
            continue
        diff = len(set(a) ^ set(b))
        la, lb = sum(map(len, a)), sum(map(len, b))
        print(f'== ls vs prod lang {l}: ' + ('same text' if diff == 0 else f'{diff} differing lines') +
              f' (ls {len(a)} lines/{la} chars, prod {len(b)} lines/{lb} chars)')
        if lb > la * 1.02:
            print(f'!! STOP: prod text of lang {l} is longer than ls - the audit base (ls) would drop prod text')
    except FileNotFoundError as e:
        print('== compare lang', l, 'missing', e.filename)

# 2. xlsx
z = zipfile.ZipFile(XLSX)


def rows(sh):
    x = z.read(f'xl/worksheets/{sh}.xml').decode()
    for r in re.findall(r'<row[^>]*>(.*?)</row>', x, re.S):
        d = {}
        for ref, body in re.findall(r'<c r="([A-Z]+)\d+"[^>]*>(.*?)</c>', r, re.S):
            t = re.findall(r'<t[^>]*>(.*?)</t>', body, re.S) or re.findall(r'<v>(.*?)</v>', body)
            d[ref] = html.unescape(''.join(t))
        yield d


for d in rows('sheet2'):
    if d.get('A') == aid:
        print(f"== xlsx article: views={d.get('B')} verdict={cut(d.get('K'), 200)}")
n = 0
for d in rows('sheet3'):
    if d.get('A') == aid:
        n += 1
        e = d.get('E', '')
        q = d.get('F') or (e if e not in ('да', 'нет') else '')
        print(f"-- {n} [{d.get('D')}{' DANGER' if e == 'да' else ''}] my={cut(d.get('I'), 40)}\n"
              f"   Q: {cut(q, 200)}\n   ERR: {cut(d.get('G'), 200)}\n   FIX: {cut(d.get('H'), 110)}")
print(f'== xlsx findings: {n}')

# 3. verify_w1
try:
    for line in open(os.path.join(W, 'vw1', 'result.tsv')):
        c = line.rstrip('\n').split('\t')
        if len(c) > 7 and c[1] == aid:
            print(f'-- vw1 {c[4]} ({c[5]}) Q: {cut(c[6], 200)} | ERR: {cut(c[7], 200)}')
except FileNotFoundError:
    pass

# 4. links + images
bad, cnt, slugs = [], collections.Counter(), []
for l in ('2', '3'):
    f = os.path.join(A, 'ls', f'cur_{l}.html')
    if not os.path.exists(f):
        continue
    h = open(f).read()
    urls = set(re.findall(r'href="([^"#]+)"', h)) | set(re.findall(r'src="([^"]+)"', h))
    for u in sorted(urls):
        if u.startswith('http') and 'radio-shop.com.ua' not in u:
            cnt['external'] += 1
            continue
        path = re.sub(r'^https?://[^/]+', '', u)
        if not path.startswith('/'):
            path = '/' + path
        if l == '2' and not re.search(r'\.(jpe?g|png|webp|gif|svg)$', path, re.I):
            slugs.append(path.strip('/'))
        for site, (cfg, host, port) in SITES.items():
            code = run(['curl', '-sk', '-o', '/dev/null', '-w', '%{http_code}', '-H', f'Host: {host}',
                        f'https://127.0.0.1:{port}{path}']).strip()
            cnt[code] += 1
            if code != '200':
                bad.append(f'{site} {code} {path}')
    if 'googleusercontent' in h:
        bad.append(f'lang {l}: googleusercontent in body')
print('== links/images status counts:', dict(cnt))
for b in bad[:20]:
    print('   ', b)

# 5. candidates from linked categories (prod, in stock) -> cand.txt
php = r'''<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db('/var/www/radio-shop.com.ua/html/config.php'); $db->query("SET SESSION TRANSACTION READ ONLY");
foreach(array_slice($argv,1) as $k){ $k=$db->real_escape_string($k);
 $c=$db->query("select substring_index(query,'=',-1) from oc_seo_url where keyword='$k' and query like 'category_id=%' limit 1")->fetch_row()[0]??0;
 if(!$c) continue; echo "## $k\n";
 $r=$db->query("select p.product_id,p.quantity,date(p.date_modified),round(p.price),left(d.name,95) from oc_product p join oc_product_description d on d.product_id=p.product_id and d.language_id=2 join oc_product_to_category pc on pc.product_id=p.product_id where p.status=1 and p.quantity>0 and pc.category_id in (select category_id from oc_category_path where path_id=$c) group by p.product_id order by p.date_modified desc limit 25");
 while($x=$r->fetch_row()) echo implode(' | ',$x),"\n"; }
'''
pf = os.path.join(A, 'out', 'cand.php')
open(pf, 'w').write(php)
cand = run([PHP, pf] + sorted(set(slugs)))
open(os.path.join(A, 'cand.txt'), 'w').write(cand)
secs = re.findall(r'^## (.+)$', cand, re.M)
print(f"== cand.txt: {len([x for x in cand.splitlines() if x and not x.startswith('##')])} in-stock products "
      f"from {len(secs)} linked categories: {', '.join(secs)[:300]}")
print('== next: write aNNN/facts.q, run ./run_facts.sh aNNN in background; ./shortlist.sh aNNN/cand.txt "<topic>"')
