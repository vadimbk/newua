#!/usr/bin/env python3
"""match.py <work dir> <ru|ua>: search pages of virok.com.ua (site/search[_ua]/<code>.html) -> pages_<lang>.tsv (file, url) for fetch.py and match_<lang>.tsv
(code, url, name). A product is taken only when its own code field equals ours."""
import html, os, re, sys
W, L = sys.argv[1:3]; D = W + '/site/search' + ('_ua' if L == 'ua' else ''); P = []; M = []; miss = []
for f in sorted(os.listdir(D)):
    if not f.endswith('.html'): continue
    k = f[:-5]; s = open(D + '/' + f, encoding='utf-8', errors='replace').read(); hit = []
    for u, n, c in re.findall(r'(?s)class="product-name"><a href="([^"]+)" title="([^"]*)".{0,900}?class="sku-label">[^<]*</span>\s*([^<]*?)\s*</div>', s):
        if c.strip().upper() == k.upper(): hit.append((u, html.unescape(n)))
    if not hit:
        m = re.search(r'(?s)<h1[^>]*>(.*?)</h1>.{0,1500}?class="sku-label">[^<]*</span>\s*([^<]*?)\s*<', s)
        c = re.search(r'<link rel="canonical" href="([^"]+)"', s)
        if m and c and m[2].strip().upper() == k.upper(): hit.append((c[1], html.unescape(re.sub('<[^>]+>', '', m[1])).strip()))
    hit = list(dict.fromkeys(hit))
    if not hit: miss.append(k); continue
    for i, (u, n) in enumerate(hit): P.append('%s%s.html\t%s' % (k, '' if not i else '_%d' % i, u)); M.append('%s\t%s\t%s' % (k, u, n))
open(W + '/pages_%s.tsv' % L, 'w').write('\n'.join(P) + '\n'); open(W + '/match_%s.tsv' % L, 'w').write('\n'.join(M) + '\n')
print(L, 'found', len({m.split('\t')[0] for m in M}), 'pages', len(P), 'missing', len(miss), ' '.join(miss))
