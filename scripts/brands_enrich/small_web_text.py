#!/usr/bin/env python3
"""Print visible text and product image urls of saved html files."""
import re, sys, html
for f in sys.argv[1:]:
    s = open(f, encoding='utf-8', errors='replace').read()
    s = re.sub(r'(?is)<(script|style|noscript)\b.*?</\1>', ' ', s)
    imgs = re.findall(r'(?i)(?:src|href|data-src)=["\']([^"\']+\.(?:jpe?g|png|webp))["\']', s)
    s = re.sub(r'(?i)<(br|/p|/div|/li|/tr|/h\d|/td|/th)[^>]*>', '\n', s)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    lines = [re.sub(r'\s+', ' ', l).strip() for l in t.split('\n')]
    print('=====', f)
    print('\n'.join(l for l in lines if l))
    print('IMGS:', list(dict.fromkeys(imgs)))
