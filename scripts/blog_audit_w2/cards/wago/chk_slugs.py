#!/usr/bin/env python3
"""chk_slugs.py ls|prod [--set 221] - every old WAGO URL gives one 301 hop to the new URL; new URL 200 with its own hreflang link."""
import sys, subprocess, re
src = open(__file__.replace('chk_slugs.py', 'fix_wago_slugs.py')).read()
exec(src[src.index('S = {'):src.index("A1 = b'")])  # S (or S221 with --set 221)
site = sys.argv[1]
base = ['-k', '-H', 'Host: ls.radio-shop.com.ua'] if site == 'ls' else []
host = 'https://127.0.0.1:4443' if site == 'ls' else 'https://radio-shop.com.ua'
bad = 0
for _, (p, o, n) in sorted(S.items()):
    r = subprocess.run(['curl', '-s', '-o', '/dev/null', '-w', '%{http_code} %{redirect_url}'] + base + [f'{host}{p}/{o}'], capture_output=True, text=True).stdout
    code, loc = (r.split(' ', 1) + [''])[:2]
    page = subprocess.run(['curl', '-s', '-w', '\n%{http_code}'] + base + [f'{host}{p}/{n}'], capture_output=True, text=True).stdout
    can = re.search(r'hreflang="%s" href="([^"]+)"' % ('uk' if p else 'ru'), page)
    ok = code == '301' and loc.endswith(f'{p}/{n}') and page.endswith('200') and can and can.group(1).endswith(f'{p}/{n}')
    bad += not ok
    print('OK ' if ok else 'BAD', code, page[-3:], (can.group(1)[-60:] if can else 'no canonical'))
print(site, 'bad:', bad)
