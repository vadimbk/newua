#!/usr/bin/env python3
"""Build the plan of oc_product.mpn (manufacturer article) and oc_product.isbn (EAN/GTIN) values.

Only empty fields are planned. Sources (all verified 2026-12-22):
  mpn  INT-, GI-, B-, St-, TME-, V-: the supplier code after the prefix is the maker's article;
       YATO/VOREL/FLO/STHOR/LUND/FALA (V-): the TOYA article (toya.json key), exact match only -
       leading zeros are part of the article (YT-8120 and YT-08120 are different products);
       BOC- (HOEGERT): <code> of the eopt feed offer with the same EAN, else "(HT...)" in the name.
       An article is used only when it appears in the RU or UK product name.
  isbn TOYA brands: "Kod producenta" of toya.json; any product: a 12/13/14-digit EAN already in the ean field
       (8-digit values are skipped: the ean field mostly holds UKTZED customs codes).
       Every EAN needs a valid check digit. An EAN shared by two or more products is not written at all.
       GI-: "EAN (GTIN) <ean>" in the image captions of the Grand Instrument Prom feed descriptions
       (Allegro listing texts): one EAN per offer, used by no other offer, and the caption must not name
       another article of the feed (TEL05004S caption on TEL05004S-2 is rejected).
       LP-/DVS-LP- (Lechpol): lechpol_ean.tsv, EANs of lechpol.pl checked by hand against our cards
       (rows with verdict "ok" only).
  HOEGERT EAN is not stored: the product controller reads it from upc (BOC-<EAN>).

Usage: python3 -I build.py <export.jsonl> <out_dir> [--toya file ...] [--eopt feed.xml] [--gi-feed feed.xml] [--lechpol lechpol_ean.tsv] [--bosch bosch_ean.tsv] [--by-pid by_pid.tsv]
Writes plan.tsv (product_id, field, value, source) and skipped.tsv (product_id, field, reason, detail).
"""
import argparse
import html
import json
import os
import re
import xml.etree.ElementTree as ET
from collections import defaultdict

TOYA_BRANDS = {'YATO', 'VOREL', 'FLO', 'STHOR', 'LUND', 'FALA'}
PLAIN_PREFIXES = ['INT-', 'GI-', 'B-', 'ST-', 'TME-', 'V-']


def ean_ok(code):
    if not re.fullmatch(r'\d{8}|\d{12,14}', code or ''):
        return False
    digits = [int(c) for c in code]
    body, check = digits[:-1], digits[-1]
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return (10 - total % 10) % 10 == check


def alnum(s):
    return re.sub(r'[^0-9A-Z]', '', s.upper())


def in_name(article, names):
    a = alnum(article)
    return bool(a) and any(a in alnum(n) for n in names)


def load_toya(files):
    out = {}
    for f in files:
        with open(f, encoding='utf-8') as h:
            data = json.load(h)
        for key, rec in data.items():
            ean = ''
            for row in rec.get('rows', []):
                if len(row) >= 2 and row[0] == 'Kod producenta':
                    ean = row[1].strip()
            out[key.strip().upper()] = (key, ean)
    return out


def load_eopt(path):
    out = {}
    if not path:
        return out
    for _, el in ET.iterparse(path):
        if el.tag == 'offer':
            sku = (el.findtext('sku') or '').strip()
            code = (el.findtext('code') or '').strip()
            if sku and code:
                out.setdefault(sku, set()).add(code)
            el.clear()
    return out


def load_gi_feed(path):
    """vendorCode (upper) -> EAN taken from the image captions of the GI Prom feed."""
    if not path:
        return {}
    text = open(path, encoding='utf-8', errors='replace').read()
    offers = []
    for o in re.findall(r'<offer\b.*?</offer>', text, flags=re.S):
        m = re.search(r'<vendorCode>(.*?)</vendorCode>', o, flags=re.S)
        if m and m.group(1).strip():
            offers.append((m.group(1).strip().upper(), o))
    known = {alnum(vc) for vc, _ in offers if len(alnum(vc)) >= 5}
    found, owners = defaultdict(set), defaultdict(set)
    for vc, o in offers:
        own = alnum(vc)
        for m in re.finditer(r'(?i)(?:EAN[ _-]*\(?GTIN\)?|an_gtin)[ _-]*(\d{8,14})', o):
            ean = m.group(1)
            if not ean_ok(ean):
                continue
            ctx = alnum(html.unescape(o[max(0, m.start() - 300):m.start()]))
            if own not in ctx and any(k != own and k in ctx for k in known):
                continue
            found[vc].add(ean)
            owners[ean].add(vc)
    return {vc: next(iter(e)) for vc, e in found.items() if len(e) == 1 and len(owners[next(iter(e))]) == 1}


def load_lechpol(path):
    out = {}
    if not path:
        return out
    for line in open(path, encoding='utf-8'):
        if line.startswith('#') or not line.strip():
            continue
        f = line.rstrip('\n').split('\t')
        if len(f) >= 3 and f[2] == 'ok':
            out[f[0].strip().upper()] = f[1].strip()
    return out


def load_bosch(path):
    out = {}
    if not path:
        return out
    for line in open(path, encoding='utf-8'):
        if line.startswith('#') or not line.strip():
            continue
        f = line.rstrip('\n').split('\t')
        out[f[0].strip().upper()] = f[1].strip()
    return out


def load_by_pid(path):
    """Hand-checked maker/dealer pages: product_id, field (mpn, mpn_page or isbn), value, source.
    mpn needs the article in the name; mpn_page is a maker catalogue article (ACTCP00001B) whose page
    was matched to the card by hand, written without the name check."""
    out = defaultdict(dict)
    if not path:
        return out
    for line in open(path, encoding='utf-8'):
        if line.startswith('#') or not line.strip():
            continue
        f = line.rstrip('\n').split('\t')
        if f[1] not in ('mpn', 'mpn_page', 'isbn'):
            raise SystemExit('bad by-pid line: ' + line)
        out[f[0].strip()][f[1]] = (f[2].strip(), f[3].strip() if len(f) > 3 else 'page')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('export')
    ap.add_argument('out')
    ap.add_argument('--toya', nargs='*', default=[])
    ap.add_argument('--eopt', default='')
    ap.add_argument('--gi-feed', default='')
    ap.add_argument('--lechpol', default='')
    ap.add_argument('--bosch', default='')
    ap.add_argument('--by-pid', default='')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    toya = load_toya(a.toya)
    eopt = load_eopt(a.eopt)
    gi = load_gi_feed(a.gi_feed)
    lechpol = load_lechpol(a.lechpol)
    bosch = load_bosch(a.bosch)
    by_pid = load_by_pid(a.by_pid)
    rows = [json.loads(l) for l in open(a.export, encoding='utf-8')]

    plan, skipped = [], []
    ean_cand = {}  # product_id -> (ean, source)
    ean_owner = defaultdict(set)  # ean -> product ids (candidates + HOEGERT upc EANs)

    for r in rows:
        pid = r['product_id']
        brand = (r['brand'] or '').strip().upper()
        names = [html.unescape(r['name_ru'] or ''), html.unescape(r['name_uk'] or '')]
        # A comma followed by a digit without a space is part of an article (V-OK14\\3,6, EMT-5-0532-1,5);
        # ", " or a comma before a letter separates codes (DLS48480, 36; BIA10695,MAST8941).
        codes = [c.strip() for c in re.split(r',\s+|,(?=\D)', r['upc'] or '') if c.strip()]

        for c in codes:
            m = re.fullmatch(r'BOC-(\d{8,14})', c, re.I)
            if m and ean_ok(m.group(1)):
                ean_owner[m.group(1)].add(pid)

        # ---- mpn
        mpn, src = '', ''
        for c in codes:
            cu = c.upper()
            if cu.startswith('BOC-'):
                ean = c[4:]
                feed = sorted(eopt.get(ean, []))
                if len(feed) == 1:
                    mpn, src = feed[0], 'eopt'
                else:
                    m = re.search(r'\((HT[0-9A-Z][0-9A-Z-]*)\)', ' '.join(names))
                    if m:
                        mpn, src = m.group(1), 'name'
                break
            pref = next((p for p in PLAIN_PREFIXES if cu.startswith(p)), None)
            if pref:
                code = c[len(pref):].strip()
                if pref == 'V-' and brand in TOYA_BRANDS and code.upper() in toya:
                    mpn, src = toya[code.upper()][0], 'toya'
                else:
                    mpn, src = code, 'upc ' + pref
                break
        page = by_pid.get(pid, {})
        if not mpn and 'mpn_page' in page:
            mpn, src = page['mpn_page'][0], page['mpn_page'][1]
        elif not mpn and 'mpn' in page:
            mpn, src = page['mpn'][0], page['mpn'][1]
        if mpn:
            if (r['mpn'] or '').strip():
                skipped.append((pid, 'mpn', 'field not empty', r['mpn']))
            elif 'mpn_page' not in page and not in_name(mpn, names):
                skipped.append((pid, 'mpn', 'article not in name', mpn + ' | ' + names[0]))
            else:
                plan.append((pid, 'mpn', mpn, src))

        # ---- EAN candidate for isbn
        ean, esrc = '', ''
        if brand in TOYA_BRANDS:
            for c in codes:
                if c.upper().startswith('V-') and c[2:].strip().upper() in toya:
                    ean, esrc = toya[c[2:].strip().upper()][1], 'toya'
                    break
        if not ean:
            for c in codes:
                if c.upper().startswith('GI-') and c[3:].strip().upper() in gi:
                    ean, esrc = gi[c[3:].strip().upper()], 'gi feed'
                    break
        if not ean:
            for c in codes:
                m = re.fullmatch(r'(?:DVS-)?LP-(.+)', c.strip(), re.I)
                if m and m.group(1).strip().upper() in lechpol:
                    ean, esrc = lechpol[m.group(1).strip().upper()], 'lechpol'
                    break
        if not ean:
            for c in codes:
                m = re.fullmatch(r'\d?B-?([0-9A-Z]{10})', c.strip(), re.I)
                if m and m.group(1).upper() in bosch:
                    ean, esrc = bosch[m.group(1).upper()], 'bosch'
                    break
        if not ean and 'isbn' in page:
            ean, esrc = page['isbn']
        if not ean:
            e = (r['ean'] or '').strip()
            if re.fullmatch(r'\d{12,14}', e):
                ean, esrc = e, 'ean field'
        if ean:
            if not ean_ok(ean):
                skipped.append((pid, 'isbn', 'bad check digit', ean))
            else:
                ean_cand[pid] = (ean, esrc, (r['isbn'] or '').strip())
                ean_owner[ean].add(pid)

    for pid, (ean, esrc, cur) in ean_cand.items():
        if len(ean_owner[ean]) > 1:
            skipped.append((pid, 'isbn', 'EAN shared', ean + ' ' + ','.join(sorted(ean_owner[ean]))))
        elif cur:
            skipped.append((pid, 'isbn', 'field not empty', cur))
        else:
            plan.append((pid, 'isbn', ean, esrc))

    boc_shared = {e: ids for e, ids in ean_owner.items() if len(ids) > 1 and not any(i in ean_cand for i in ids)}
    with open(os.path.join(a.out, 'plan.tsv'), 'w', encoding='utf-8') as h:
        for p in plan:
            h.write('\t'.join(p) + '\n')
    with open(os.path.join(a.out, 'skipped.tsv'), 'w', encoding='utf-8') as h:
        for s in skipped:
            h.write('\t'.join(x.replace('\t', ' ') for x in s) + '\n')
    with open(os.path.join(a.out, 'hoegert_shared_ean.tsv'), 'w', encoding='utf-8') as h:
        for e, ids in sorted(boc_shared.items()):
            h.write(e + '\t' + ','.join(sorted(ids)) + '\n')

    from collections import Counter
    print('products', len(rows))
    print('plan', Counter((p[1], p[3]) for p in plan))
    print('skipped', Counter((s[1], s[2]) for s in skipped))
    print('HOEGERT EANs on several products', len(boc_shared))


if __name__ == '__main__':
    main()
