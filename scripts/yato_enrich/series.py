#!/usr/bin/env python3
"""series.py <work dir>: cards whose prose is short (< 500 characters in RU) -> series.json: [{cards, crumbs, title, codes}]. A series = the same product line of the maker
(category + title without numbers + the attributes that are not sizes agree); cards without a maker page go by our name without numbers."""
import collections, html, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); A = json.load(open(W + '/before_ls_dump.json')); T = json.load(open(W + '/toya.json')); C = json.load(open(W + '/catalog.json'))
H = os.path.dirname(os.path.abspath(__file__)); CF = dict(l.split('\t') for l in open(H + '/code_fix.tsv').read().split('\n') if l); FIXED = lambda p: CF.get(str(p.get('product_id')))  # spare parts and cards with a foreign code in upc
def code(p):
    if FIXED(p): return FIXED(p)
    n = re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip(); m = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z-]*)', p['upc']) or re.search(r'Y[TG]-(\d[\dA-Z-]*)', p['name'].get('2', '')); return n if re.fullmatch(r'\d{4,6}', n) else re.sub(r'\s', '', m.group(0)) if m else n
plain = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(s or '')))).strip()
SZ = r'''\b(?:xs|s|m|l|xl|xxl|xxxl|\dxl|ph\d?|pz\d?|sl|tx?\d*|e\d+|m\d+[x\d.,]*|h\d+|n[a-z]?\d*)\b|[\d]+(?:[.,/x×\-÷"'* ]*\d+)*\s*(?:mm|cm|m|kg|g|w|kw|v|ah|nm|ton|t|l|ml|szt|el|elem|"|''|mpa|bar|j|k|lm|hp|km)?\b'''
def key(s): return re.sub(r'[^a-z\u0105\u0107\u0119\u0142\u0144\u00f3\u015b\u017a\u017c\u0430-\u0456 ]+', ' ', re.sub(SZ, ' ', s.lower())).split()
if __name__ == '__main__':
    G = collections.defaultdict(list); n = collections.Counter()
    for i, p in A.items():
        if len(plain(p['desc'].get('2'))) >= 500 and len(plain(p['desc'].get('3'))) >= 350: n['text kept'] += 1; continue
        c = code(p); o = T.get(c) or C.get(c)
        if c in T: k = ('t', ' > '.join(o['crumbs'][2:-1]), ' '.join(key(o['crumbs'][-1])))
        else: k = ('n', '', ' '.join(key(re.sub(r'\bY[TG]-?\S+|\bV-?\d+\S*|yato|vorel|sthor|\bflo\b|fala|lund', ' ', plain(p['name'].get('2')), flags=re.I))[:5]))
        if re.search(r'^(набор|комплект|шкаф|тележк)|\bzestaw|\d+ ?(szt|elem|el\.)', plain(p['name'].get('2')).lower() + ' ' + (o['crumbs'][-1].lower() if o and o['crumbs'] else '')) and not re.search(r'wiert\w+ do metalu hss.*szt', ' '.join(o['crumbs'][-1:]).lower() if o else ''): k += (i,)  # sets differ inside: a text each
        G[k].append(i); n['need a text'] += 1
    # split a big series of sets, never more than 40 cards on one text
    S = []
    for k, v in G.items():
        for j in range(0, len(v), 40): S.append(dict(src=k[0], crumbs=k[1], title=k[2], cards=v[j:j + 40]))
    json.dump(S, open(W + '/series.json', 'w'), ensure_ascii=False); print(dict(n), 'texts', len(S), 'of one card', sum(len(s['cards']) == 1 for s in S), 'cards in series', sum(len(s['cards']) for s in S if len(s['cards']) > 1), 'by name', sum(s['src'] == 'n' for s in S))
