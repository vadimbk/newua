#!/usr/bin/env python3
"""photos.py <dir>: photos of the exact model of each card -> photos.json (pid -> urls) and photo_urls.txt.
Meters / www pages: the file name must carry the model of the card and no other model. Instruments pages: photos of the series
gallery (hash file names), marked series=true and looked through before use."""
import json, re, sys, collections, os
D = sys.argv[1]; F = json.load(open(f'{D}/facts.json'))
def mk(s): return re.sub(r'[\s\-_]+', '', s.upper())
def stem(b): return mk(re.sub(r'([\-_ ]+(\d{1,2}|scaled|\d+x\d+))+[\-_ ]*$', '', re.sub(r'\.\w+$', '', b)).replace('PLUS', '+').replace('plus', '+'))
def pick(x):
    me = mk(x['model']); al = sorted({mk(m) for m in x['models']} | {me}, key=len, reverse=True); o = []; ap = []
    def hit(b):
        k = stem(b); h = []
        for m in al:
            alt = m.rstrip('+') if m.endswith('+') and m.rstrip('+') not in al else m
            for v in dict.fromkeys((m, alt, re.sub('^(UT|LM)(?=\\d)', '', m))):
                if len(v) > 2 and re.search(r'(?<![0-9A-Z])' + re.escape(v) + r'(?![A-Z+0-9])', re.sub(r'(CURRENT|VOLTAGE|TEMP|MEAS|APPL|TEST|RESIST|CAPAC|NCV|FREQ).*$', '', k) if v == m or 1 else k): h.append(m); break
        return h
    single = len(x['models']) == 1
    for u, b, pg in x['imgs']:
        if pg[0] == 'i': continue
        h = hit(b)
        if h == [me] or (single and not h and not re.search(r'UT\d|LM\d', stem(b))): o.append(u)
    return list(dict.fromkeys(o))
if __name__ == '__main__':
    R = {}; U = collections.OrderedDict(); n = collections.Counter(); none = []
    CARD = json.load(open(f'{D}/cards_ls.json'))  # cards with the fewest photos first
    for p, x in sorted(F.items(), key=lambda q: len([i for i in CARD[q[0]]['i'] if i])):
        o = pick(x); s = []
        if not o: s = [u for u, b, pg in x['imgs'] if pg[0] == 'i']
        R[p] = dict(exact=o, series=s); [U.setdefault(u) for u in o + s]
        n['exact' if o else 'series' if s else 'none'] += 1
        if not o and not s: none.append((x['model'], x['page'], [i[1] for i in x['imgs']][:5]))
    json.dump(R, open(f'{D}/photos.json', 'w'), indent=1); open(f'{D}/photo_urls.txt', 'w').write('\n'.join(U) + '\n')
    print(dict(n), len(U), 'files', collections.Counter(u.split('/')[2] for u in U)); [print(*z) for z in none[:45]]
