#!/usr/bin/env python3
"""facts.py <work dir>: every Bosch card -> facts.json {pid: {...}} and pairs.json (UK<->RU spec names and values seen on aligned pages).
Sources per article, newest first: live ua_uk + kz_ru (bosch-professional.com 2026), archive UK_/RU_ (web.archive.org, 2018-2025),
live pl_pl/de_de/gb_en/br_pt and archive OT_ (facts only, other language). A page whose JSON-LD sku is another article is not used.
Two pages of one article are aligned when they have the same number of spec rows with the same numbers in every value."""
import json, os, re, sys, glob, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from parse_old import parse as parse_any
from parse_diy import parse as parse_diy
W = sys.argv[1]
ids = [l.rstrip('\n').split('\t') for l in open(W + '/bosch_ids.tsv')]
live = json.load(open(W + '/facts_live.json'))
nums = lambda s: re.findall(r'\d+', s.replace('.', '').replace(',', ''))
def arch(key, art):
    f = '%s/arch/%s.html' % (W, key)
    if not os.path.exists(f): return None
    s = open(f, encoding='utf-8', errors='replace').read(); o = parse_any(s, art)
    o['url'] = (re.match(r'<!-- URL (\S+)', s) or [None, ''])[1]; o['src'] = 'arch'
    return o
def ok(o, art): return o and (not o.get('sku') or o['sku'].upper() == art.upper()) and (o['specs'] or o['kit'] or o['bullets'] or o['summary'])
def aligned(a, b): return a and b and len(a['specs']) == len(b['specs']) and all(nums(x[2]) == nums(y[2]) for x, y in zip(a['specs'], b['specs']))
NP = collections.defaultdict(collections.Counter); VP = collections.defaultdict(collections.Counter); SP = collections.defaultdict(collections.Counter)
out = {}; st = collections.Counter()
for pid, art, upc, qty, price in ids:
    if not art: art = re.sub(r'^\d?B-?', '', upc)
    art = art.replace('\u0421', 'C')  # one card holds a Cyrillic C
    L = live.get(art, {}) if art != '0611913120' else {}
    for loc in L: L[loc]['src'] = 'live'
    uk = L.get('ua_uk') if ok(L.get('ua_uk'), art) else None
    ru = L.get('kz_ru') if ok(L.get('kz_ru'), art) else None
    auk, aru = arch('UK_' + art, art), arch('RU_' + art, art)
    if not ok(auk, art): auk = arch('UK2_' + art, art)   # oldest layout (2011-2017)
    if not ok(aru, art): aru = arch('RU2_' + art, art)
    if not ok(auk, art): auk = None
    if not ok(aru, art): aru = None
    def diy(loc):
        f = '%s/diy/pages/%s_%s.html' % (W, loc, art)
        if not os.path.exists(f): return None
        o = parse_diy(open(f, encoding='utf-8', errors='replace').read(), art); o['src'] = 'diy'
        return o if ok(o, art) else None
    duk = diy('uk-ua'); dru = diy('ru-kz') or diy('ru-by') or diy('ru-ru')
    other = [dict(L[l], loc=l) for l in ('pl_pl', 'de_de', 'gb_en', 'br_pt') if ok(L.get(l), art)]
    aot = arch('OT_' + art, art)
    if ok(aot, art): other.append(dict(aot, loc='arch_other'))
    for a, b in ((uk, ru), (auk, aru), (duk, dru)):
        if aligned(a, b):
            for x, y in zip(a['specs'], b['specs']):
                NP[x[1]][y[1]] += 1; SP[x[0]][y[0]] += 1
                if not re.search(r'\d', x[2]) or x[2] != y[2]: VP[x[2]][y[2]] += 1
            for x, y in zip(a['kit'], b['kit']) if len(a['kit']) == len(b['kit']) else (): VP['KIT:' + x]['KIT:' + y] += 1
    # the newest pair of pages is the base; a lone RU or UK page of the other era fills the missing language
    if uk or ru: base = 'live'; U, R = uk, ru
    elif auk or aru: base = 'arch'; U, R = auk, aru
    elif duk or dru: base = 'diy'; U, R = duk, dru
    elif other: base = 'other'; U = R = None
    else: base = 'none'; U = R = None
    if base == 'live' and not R and aligned(U, aru): R = aru
    if base == 'live' and not U and aligned(R, auk): U = auk
    inh = ''
    if base == 'none':  # same model with another kit (inherit_pick.json): specs only, never its kit, EAN or name
        for f_ in sorted(glob.glob('%s/inherit/%s_*.html' % (W, pid))):
            _, sib, loc = os.path.basename(f_)[:-5].split('_', 2)
            t = open(f_, encoding='utf-8', errors='replace').read()
            o = parse_diy(t, sib) if '__NEXT_DATA__' in t else parse_any(t, sib)
            if not (o['specs'] or o['bullets']): continue
            o.update(kit=[], gtin='', src='inherit', sibling=sib); inh = sib
            if loc == 'ua_uk' and not U: U = o
            elif loc.endswith('_ru') and not R: R = o
            else: other.append(dict(o, loc='inherit_' + loc))
        if U or R: base = 'inherit'
    if base == 'none':
        other += [dict(o, loc='diy_' + l) for l in ('pl-pl', 'de-de', 'en-gb') for o in [diy(l)] if o]
        if other: base = 'other'
    gt = [x['gtin'] for x in (uk, ru, auk, aru, duk, dru, *other) if x and x.get('gtin') and x.get('src') != 'inherit']
    st[base] += 1; st['uk+ru' if U and R else 'uk only' if U else 'ru only' if R else 'no ru/uk'] += 1
    out[pid] = {'article': art, 'base': base, 'sibling': inh, 'uk': U, 'ru': R, 'aligned': bool(aligned(U, R)), 'other': other, 'arch_uk': auk if U is not auk else None,
                'arch_ru': aru if R is not aru else None, 'gtin': collections.Counter(gt).most_common(1)[0][0] if gt else '', 'gtins': sorted(set(gt))}
json.dump(out, open(W + '/facts.json', 'w'), ensure_ascii=False, indent=0)
json.dump({'names': {k: v.most_common() for k, v in NP.items()}, 'values': {k: v.most_common() for k, v in VP.items()}, 'sections': {k: v.most_common() for k, v in SP.items()}},
          open(W + '/pairs.json', 'w'), ensure_ascii=False, indent=0)
print(dict(st))
