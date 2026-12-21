#!/usr/bin/env python3
"""s30_pages.py <found.txt of s30_search.py> <out dir> <digest.txt>: loads the shop pages found for each card and writes a digest: title, attributes, description, photo"""
import collections, hashlib, html, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
F, O, D = sys.argv[1:4]; os.makedirs(O, exist_ok=True); UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
bad = re.compile(r'market\.yandex|ozon\.ru|alibaba|aliexpress|amazon|ebay|wildberries|megamarket|avito|pinterest|youtube|olx|/search|Binokulyarnye-ochki-s-podsvetkoj'); T = collections.OrderedDict(); pid = None
for l in open(F, encoding='utf-8', errors='replace'):
    if l.startswith('## '): pid = l.split()[1]; continue
    n, _, u = l.strip().rpartition(' | ')
    if u.startswith('http') and not bad.search(u) and u not in T and sum(1 for x in T.values() if x[0] == pid) < 9: T[u] = (pid, n)
def text(s): return re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', s)))).strip()
def go(u):
    p = os.path.join(O, hashlib.md5(u.encode()).hexdigest()[:10] + '.html')
    if not os.path.exists(p): subprocess.run(['curl', '-skL', '--compressed', '-m', '20', '-A', UA, '-o', p, u])
    if not os.path.exists(p): return u, None
    t = open(p, 'rb').read(); t = t.decode('cp1251' if re.search(rb'charset=["\']?windows-1251', t[:3000], re.I) else 'utf-8', 'replace'); m = re.search(r'og:image["\'][^>]*content=["\']([^"\']+)|content=["\']([^"\']+)["\'][^>]*og:image', t); at = []; de = ''
    if 'prom.ua' in u or 'images.prom' in t:
        j = html.unescape(t).replace('\\"', '"')
        for a in re.finditer(r'"name":"([^"]{2,60})","group":[^{}]*?"values":\[\{[^\]]*?"value":"([^"]{1,120})"', j): at.append(a[1] + '=' + a[2])
        x = re.search(r'"description(?:Full|Plain)":"(.{20,6000}?)","', t); de = text(re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), x[1]).replace('\\n', ' ').replace('\\"', '"')) if x else ''
    b = re.sub(r'<(script|style|noscript|svg|header|footer|nav)\b.*?</\1>', ' ', t, flags=re.S); b = text(b)
    if not de:
        k = [i.start() for i in re.finditer(r'(?:Характеристик|Опис|Описание|Технические|Технічні|Specification)', b)]; de = ' ... '.join(b[i:i + 700] for i in k[:3]) or b[:900]
    return u, (len(t), html.unescape((m[1] or m[2]) if m else ''), list(dict.fromkeys(at)), de)
with ThreadPoolExecutor(12) as ex: R = dict(ex.map(go, T))
o = []; last = None
for u, (p, n) in T.items():
    if p != last: o.append('#### ' + p); last = p
    r = R[u]
    if not r: o.append('- FAIL ' + u); continue
    o.append('- %s | %s\n  IMG %s\n  A %s\n  D %s' % (n[:110], u, r[1], '; '.join(r[2])[:700], r[3][:1100]))
open(D, 'w', encoding='utf-8').write('\n'.join(o) + '\n'); print(len(T), 'pages', sum(1 for r in R.values() if not r), 'failed', os.path.getsize(D))
