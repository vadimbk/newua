#!/usr/bin/env python3
"""Probe a URL through every PROXY*/RPROXY* exit of the project .env, plain requests and curl_cffi.

Usage: python3 probe_proxies.py <url> [<url> ...]
Prints one line per (url, route, client): HTTP status, body size, Cloudflare challenge flag.
Proxy values are never printed.
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import requests
from curl_cffi import requests as creq

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def routes():
    out = [('direct', None)]
    for line in open(os.path.join(ROOT, '.env'), encoding='utf-8'):
        m = re.match(r'^(R?PROXY[A-Z0-9_]*)=(.+)$', line.strip())
        if m:
            v = m.group(2).strip().strip('"\'')
            if '://' not in v:
                v = 'http://' + v
            out.append((m.group(1), v))
    return out


def challenge(body):
    b = body[:20000].lower()
    return any(k in b for k in ('cf-chl', 'challenge-platform', 'just a moment', 'attention required', 'cf_chl_opt'))


def probe(args):
    url, name, proxy, client = args
    px = {'http': proxy, 'https': proxy} if proxy else None
    try:
        if client == 'plain':
            r = requests.get(url, proxies=px, timeout=20, headers={'User-Agent': UA})
        else:
            r = creq.get(url, proxies=px, timeout=20, impersonate='chrome')
        body = r.text
        return url, name, client, str(r.status_code), len(body), 'CF' if challenge(body) else '-'
    except Exception as e:
        return url, name, client, 'ERR', 0, type(e).__name__


def main():
    jobs = [(u, n, p, c) for u in sys.argv[1:] for n, p in routes() for c in ('plain', 'cffi')]
    with ThreadPoolExecutor(16) as ex:
        for row in ex.map(probe, jobs):
            print('\t'.join(str(x) for x in row), flush=True)


if __name__ == '__main__':
    main()
