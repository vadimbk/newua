#!/usr/bin/env python3
"""bf_scan.py ID... - backfill scan: dump current ls+prod into aNNN/bf/{ls,prod}, report ls!=prod,
UK alts equal to RU or with Russian-only letters, RU/UK tag-sequence equality, href count mismatch."""
import sys, os, re, subprocess, html
W = os.path.dirname(os.path.abspath(__file__)); PHP = '/usr/local/lsws/lsphp74/bin/php'
CFG = {'ls': '/var/www/ls.radio-shop.com.ua/html/config.php', 'prod': '/var/www/radio-shop.com.ua/html/config.php'}
RUL = re.compile('[ыэъёЫЭ]')
UKL = re.compile('[іїєґІЇЄ]')
alts = lambda s: re.findall(r'<img[^>]*?alt="([^"]*)"', s)
tags = lambda s: re.findall(r'<(/?\w+)', s)
for aid in sys.argv[1:]:
    b = os.path.join(W, 'a' + aid, 'bf')
    for s, c in CFG.items():
        os.makedirs(f'{b}/{s}', exist_ok=True)
        open(f'{b}/{s}/dump.txt', 'w').write(subprocess.run([PHP, os.path.join(W, 'dump_art.php'), c, aid, f'{b}/{s}'], capture_output=True, text=True).stdout)
    ru, uk = (open(f'{b}/prod/cur_{l}.html').read() for l in '23')
    same = all(open(f'{b}/ls/cur_{l}.html').read() == open(f'{b}/prod/cur_{l}.html').read() for l in '23')
    ar, au = alts(ru), alts(uk)
    bad = [i for i, a in enumerate(au) if (i < len(ar) and a == ar[i] and a) or (RUL.search(a) and not UKL.search(a)) or (a and not UKL.search(a) and i < len(ar) and a == ar[i])]
    hr, hu = re.findall(r'href="([^"]+)"', ru), re.findall(r'href="([^"]+)"', uk)
    print(f'a{aid}: ls==prod {same} | imgs ru {len(ar)} uk {len(au)} | uk alt RU-like idx {bad} | tags eq {tags(ru) == tags(uk)} | hrefs {len(hr)}/{len(hu)}')
