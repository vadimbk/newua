#!/usr/bin/env python3
"""Parse rcscomponents product pages, download their PDF datasheets, write src/yihua-gz-second/rcs/parsed.json.
'--fetch' downloads missing PDFs (run without -I, needs curl_cffi); without it only parses."""
import re, json, glob, os, sys, time, html, subprocess
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/yihua-gz-second/rcs/'
BASE = 'https://www.rcscomponents.kiev.ua'
os.makedirs(D + 'pdf', exist_ok=True)
res = {}
for f in sorted(glob.glob(D + 'products/*.html')):
    h = open(f, errors='ignore').read(); code = os.path.basename(f)[:-5]
    ld = {}
    i = h.find('<script type="application/ld+json">{"@context":"http://schema.org","@type":"Product"')
    if i >= 0:
        i = h.find('>', i) + 1
        ld = json.loads(h[i:h.find('</script>', i)], strict=False)
    body = ''
    if i >= 0:
        a = h.find('</script>', i) + 9
        b = h.find('<div class="col-md-2">', a)
        body = re.sub(r'<(br|/p|/li|/tr|/div|/h\d)\b[^>]*>', '\n', h[a:b])
        body = html.unescape(re.sub(r'</?[A-Za-z!][^>]*>', '', body))
        body = '\n'.join(l.strip() for l in body.split('\n') if l.strip())
    pdfs = []
    for part in h.split('href="')[1:]:
        u = part[:part.find('"')]
        if u.lower().endswith('.pdf') and u not in pdfs and 'yihua' in u.lower():
            pdfs.append(u)
    a = h.find('<h1'); title = html.unescape(re.sub(r'<[^>]+>', '', h[h.find('>', a) + 1:h.find('</h1>', a)])).strip()
    u = h.find('og:url" content="'); url = h[u + 17:h.find('"', u + 17)]
    img = ld.get('image') or []
    res[code] = {'url': url, 'raw': 'save/brands_20261222/src/yihua-gz-second/rcs/products/%s.html' % code,
                 'title': title, 'body': body, 'desc': html.unescape(ld.get('description', '')),
                 'images': [img] if isinstance(img, str) else img, 'pdfs': pdfs}
if '--fetch' in sys.argv:
    from curl_cffi import requests
    s = requests.Session(impersonate='chrome')
    for r in res.values():
        for u in r['pdfs']:
            f = D + 'pdf/' + u.rsplit('/', 1)[1]
            if os.path.exists(f):
                continue
            x = s.get(u if u.startswith('http') else BASE + '/' + u.lstrip('/'), timeout=90)
            if x.status_code == 200 and x.content[:4] == b'%PDF':
                open(f, 'wb').write(x.content)
            else:
                print('bad', x.status_code, u)
            time.sleep(2)
for f in glob.glob(D + 'pdf/*.pdf'):
    if not os.path.exists(f[:-4] + '.txt'):
        subprocess.run(['nice', '-n', '19', 'pdftotext', '-layout', f, f[:-4] + '.txt'])
json.dump(res, open(D + 'parsed.json', 'w'), indent=1, ensure_ascii=False)
print(len(res), len(glob.glob(D + 'pdf/*.pdf')))
