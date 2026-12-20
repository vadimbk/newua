#!/usr/bin/env python3
"""
Download the cables.kiev.ua product pages (RU and UK) of the given codes. Read-only for the site and for our DB.

Run: python3 -I scripts/tcom/tcom_pages_fetch.py --base=save/tcom --list=<tsv: code, url> [--workers=2]
Result: <base>/pages/<ru|uk>/<code>.html.gz ("/" in a code becomes "_"), log on stdout. Pages already on disk are skipped,
so the run can be repeated after a stop. A page is kept only when it shows the requested code in the requested language.
"""
import gzip
import html
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

LANGS = {'ru': ('ru', 'ru'), 'uk': ('ua-uk', 'ua')}    # dir: (language cookie, <html lang>)


def fetch(job):
    code, url, lang, path = job
    cookie, want = LANGS[lang]
    err = ''
    for n in range(3):
        p = subprocess.run(['curl', '-sSL', '--fail', '--compressed', '-m', '60', '-A', 'Mozilla/5.0',
                            '-b', 'language=' + cookie, url], capture_output=True)
        page = p.stdout.decode('utf-8', 'replace')
        if p.returncode != 0:
            err = p.stderr.decode('utf-8', 'replace').strip()
        elif not re.search(r'<html[^>]*lang="%s"' % want, page):
            err = 'other language'
        elif code not in html.unescape(page).upper():
            err = 'code not on the page'
        else:
            with gzip.open(path + '.tmp', 'wt', encoding='utf-8') as f:
                f.write(page)
            os.replace(path + '.tmp', path)
            time.sleep(0.3)
            return None
        time.sleep(3 * (n + 1))
    return '%s %s %s: %s' % (code, lang, url, err)


def main():
    a = dict(x[2:].partition('=')[::2] for x in sys.argv[1:])
    jobs, total = [], 0
    for lang in LANGS:
        os.makedirs(os.path.join(a['base'], 'pages', lang), exist_ok=True)
    with open(a['list'], encoding='utf-8') as f:
        for line in f:
            code, url = line.rstrip('\n').split('\t')[:2]
            for lang in LANGS:
                total += 1
                path = os.path.join(a['base'], 'pages', lang, code.replace('/', '_') + '.html.gz')
                if not os.path.exists(path):
                    jobs.append((code, url, lang, path))
    print('%s pages wanted %d, to download %d' % (time.strftime('%H:%M:%S'), total, len(jobs)), flush=True)
    failed = []
    with ThreadPoolExecutor(int(a.get('workers', 2))) as ex:
        for n, r in enumerate(ex.map(fetch, jobs), 1):
            if r:
                failed.append(r)
                print('FAILED ' + r, flush=True)
            if n % 500 == 0:
                print('%s %d of %d, failed %d' % (time.strftime('%H:%M:%S'), n, len(jobs), len(failed)), flush=True)
    print('%s done %d, failed %d' % (time.strftime('%H:%M:%S'), len(jobs) - len(failed), len(failed)), flush=True)


if __name__ == '__main__':
    main()
