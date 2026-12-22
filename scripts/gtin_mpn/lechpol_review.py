#!/usr/bin/env python3
"""Pair lechpol.pl records (lechpol_fetch.py output) with our cards and flag differences for a manual check.

Flags: 'brand' when both sides name a real brand and they differ; 'nums' when a number of the Polish name
(size, power, length, count) is missing from our RU and UK names; 'shared' when one Lechpol code is on several
active cards. Rows without flags are clean.

Usage: python3 -I lechpol_review.py <export.jsonl> <lechpol dir> > review.tsv
Columns: flags, product_id, code, ean, lechpol brand, our brand, Polish name, our RU name
"""
import html
import json
import os
import re
import sys

GENERIC = {'', 'inne', 'china', 'kitay', '\u043a\u0438\u0442\u0430\u0439', '\u0431\u0435\u0437 \u0431\u0440\u0435\u043d\u0434\u0430', 'noname'}


def ean_ok(e):
    if not re.fullmatch(r'\d{8}|\d{12,14}', e or ''):
        return False
    d = [int(c) for c in e]
    t = sum(x * (3 if i % 2 == 0 else 1) for i, x in enumerate(reversed(d[:-1])))
    return (10 - t % 10) % 10 == d[-1]


def nums(s):
    return {x.replace(',', '.').rstrip('0').rstrip('.') if '.' in x.replace(',', '.') else x
            for x in re.findall(r'\d+(?:[.,]\d+)?', s)}


def main():
    rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
    by = {}
    for r in rows:
        if r['status'] != '1' or (r['isbn'] or '').strip():
            continue
        for c in re.split(r',\s+|,(?=\D)', r['upc'] or ''):
            m = re.fullmatch(r'(?:DVS-)?LP-(.+)', c.strip(), re.I)
            if m:
                by.setdefault(m.group(1).strip().upper(), []).append(r)
    for f in sorted(os.listdir(sys.argv[2])):
        j = json.load(open(os.path.join(sys.argv[2], f), encoding='utf-8'))
        e = (j.get('ean') or '').strip()
        if not (j.get('found') and ean_ok(e)):
            continue
        key = j['key'].upper()
        cards = by.get(key, [])
        for r in cards:
            ours = html.unescape(r['name_ru'] or '') + ' ' + html.unescape(r['name_uk'] or '')
            flags = []
            lb, ob = (j.get('brand') or '').strip().lower(), (r['brand'] or '').strip().lower()
            if lb not in GENERIC and ob not in GENERIC and lb != ob and lb not in ob and ob not in lb:
                flags.append('brand')
            if nums(j.get('name_pl', '')) - nums(ours):
                flags.append('nums:' + ','.join(sorted(nums(j.get('name_pl', '')) - nums(ours))))
            if len(cards) > 1:
                flags.append('shared')
            if j.get('match') != 'exact':
                flags.append('match:' + str(j.get('match')))
            print('\t'.join([' '.join(flags) or 'clean', r['product_id'], key, e, j.get('brand', ''), r['brand'] or '',
                             (j.get('name_pl') or '')[:90], html.unescape(r['name_ru'] or '')[:110]]))


if __name__ == '__main__':
    main()
