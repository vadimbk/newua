#!/usr/bin/env python3
"""bf_pagecheck.py ID... - live pages (prod + ls:4443, RU+UK) contain every heading, alt and href of aNNN/bf/new_L.html."""
import re, subprocess, html, sys
bad = []; n = 0
for aid in sys.argv[1:]:
    urls = dict(re.findall(r'^url (\d): (\S+)', open(f'a{aid}/bf/prod/dump.txt').read(), re.M))
    for l in '23':
        path = ('/' if l == '2' else '/uk/') + urls[l]
        new = open(f'a{aid}/bf/new_{l}.html').read()
        need = [html.unescape(x) for x in re.findall(r'<h[23][^>]*>(.*?)</h[23]>', new) + re.findall(r'alt="([^"]*)"', new)]
        need += ['href="%s"' % x for x in re.findall(r'href="([^"]+)"', new)]
        for host, args in (('prod', ['https://radio-shop.com.ua' + path]), ('ls', ['-k', '-H', 'Host: ls.radio-shop.com.ua', 'https://127.0.0.1:4443' + path])):
            r = subprocess.run(['curl', '-s', '-w', '\n%{http_code}'] + args, capture_output=True, text=True).stdout
            code = r.rsplit('\n', 1)[1]; page = html.unescape(r); n += 1
            miss = [x for x in need if x not in page and html.unescape(x) not in page]
            if code != '200' or miss: bad.append((aid, l, host, code, miss[:3]))
print(n, 'pages checked; problems:', bad or 'none')
