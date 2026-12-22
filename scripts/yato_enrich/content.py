#!/usr/bin/env python3
"""content.py <txt dir> <work dir> ..: attr_plan.json + photos_final.json + texts -> <work dir>/content.json for toya_enrich.php; report.txt = what needs an eye.
Texts: pid_text.tsv (by hand), then the text of the series ({CODE} and {1}.. put in, the size sentence goes when a value is missing), otherwise the long text of the card without specs and kits."""
import collections, glob, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../lib']; import long_text, kit_purpose, func_desc
D = sys.argv[1]; I = json.load(open(D + '/index.json')); rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip()] if os.path.exists(f) else []
TX = {r[0]: r for f in sorted(glob.glob(D + '/part_??.out.tsv')) for r in rd(f) if len(r) == 7}; FX = rd(H + '/txt_fix.tsv'); HAND = {r[0]: r[1:] for r in rd(H + '/pid_text.tsv')}; rep = []; st = collections.Counter()
for s, a, b in sorted(FX, key=lambda r: r[0][0] == '*'):  # single texts first
    if s[0] == '*':  # * all fields, *r Russian ones, *u Ukrainian ones
        for t in TX.values(): t[1:] = [re.sub(a, b, x) if s == '*' or (s == '*r') == (n < 3) else x for n, x in enumerate(t[1:])]
    elif s in TX:
        n = sum(a in x for x in TX[s][1:]); TX[s][1:] = [x.replace(a, b) for x in TX[s][1:]]
        if not n: rep.append('fix not found\t%s\t%s' % (s, a))
PS = {r[0]: r[1:] for r in rd(H + '/pid_sub.tsv')}
NF = json.load(open('save/yato_20261221/names_fix.json')) if os.path.exists('save/yato_20261221/names_fix.json') else {}
def renamed(i, l, z):
    """a kept text opens with the old name of the card: put the corrected one"""
    x = NF.get(i, {}).get(l)
    if not x: return z
    t = html.unescape(html.unescape(z)).replace('\xa0', ' '); r = r'\s+'.join(re.escape(w) for w in x[0].split()); t2 = re.sub(r, lambda _: x[1], t, count=1)
    if t2 == t: rep.append('old name not in the text\t%s %s\t%s' % (i, l, x[1][:80])); return z
    return t2
WHO = {c: (s, x) for s, x in I.items() for c in x['cards']}
CF = dict(rd(H + '/code_fix.tsv'))
def code(i, p):
    n = html.unescape(html.unescape(p['name'].get('2', ''))); m = re.search(r'Y[TG]-\d[\dA-Z]*(?:-\d+)?', CF.get(i, '')) or CF.get(i, '') != '-' and re.search(r'Y[TG]\s?-\s?\d[\dA-Z]*(?:-\d+)?', p['upc']) or re.search(r'Y[TG]-\d[\dA-Z]*(?:-\d+)?(?=\W*$)', n) or re.search(r'Y[TG]\s?-\s?\d[\dA-Z]*(?:-\d+)?', p['upc']) or re.search(r'Y[TG]-\d[\dA-Z]*(?:-\d+)?', n)
    if m: return re.sub(r'\s', '', m.group(0))
    m = re.fullmatch(r'\s*\w?V-\s*([\dA-Z-]+)', p['upc']) or re.search(r'\b(T?\d{5})\b(?=\W*$)', n); return m.group(1) if m else ''
UN = re.compile(r'(?<=[\d ])(' + '\u043c\u043c|\u043a\u0433|\u0412\u0442|\u041d\u043c|\u0441\u043c|\u0448\u0442|\u0431\u0430\u0440|\u041c\u041f\u0430|\u043b\u043c|\u043c\u0410\u0447|\u043c\u0410\u0433|\u0412|\u0410|\u0433|\u043c|\u043b|\u0447|\u00b0|\u00b0C' + r')\s+\1(?!\w)')  # the unit stands in the value and in the sentence
BR = re.compile(r'YATO|VOREL|STHOR|\bFLO\b|LUND|FALA|STEELY|POWER UP', re.I)
def value(v, name):
    v = re.sub(r'\s*\bAC/DC\b|\s*\b(?:AC|DC)\b', '', v).strip()
    return v
def fill(t, attrs, toks, uk):
    """size sentence with the values of the card, '' when one is missing"""
    if t in ('-', ''): return ''
    V = {a[0]: a[3 if uk else 2] for a in attrs}
    for k in sorted(set(re.findall(r'\{(\d+)\}', t))):
        n = toks[int(k) - 1]
        if n not in V or len(V[n]) > 90: st['size sentence dropped'] += 1; return ''
        t = t.replace('{%s}' % k, value(V[n], n))
    return t
for W in sys.argv[2:]:
    A = json.load(open(W + '/before_ls_dump.json')); P = json.load(open(W + '/attr_plan.json')); PH = json.load(open(W + '/photos_final.json')); C = {}
    for i, p in A.items():
        at = P[i]['attrs']; c = dict(desc={}, attrs=at, **{'del': P[i]['del']}); ph = PH.get(i, {}); c.update(main=ph.get('main', ''), extra=ph.get('extra', []))
        if i in HAND: r = HAND[i]; c['desc'] = {'2': '<p>%s</p>\n<p>%s</p>' % (r[0], r[1]), '3': '<p>%s</p>\n<p>%s</p>' % (r[2], r[3])}; st['text by hand'] += 1
        elif i in WHO:
            s, x = WHO[i]; t = TX.get(s)
            if not t: st['no text yet'] += 1
            else:
                nb = {b.upper() for b in BR.findall(html.unescape(p['name'].get('2', '')))}; b0 = x['brand'].upper()
                if len(nb) == 1 and b0 not in nb: t = [re.sub(r'\b%s\b' % b0, min(nb), z) for z in t]; st['brand by the name'] += 1  # the series took the brand of the maker page
                k = code(i, p); rs, us = fill(t[3], at, x['tokens'], 0), fill(t[6], at, x['tokens'], 1)
                if not rs or not us: rs = us = ''
                if not k: rep.append('no code\t%s\t%s' % (i, p['name']['2']))
                f = lambda z: re.sub(r',\s*\.', '.', re.sub(r'\s+([.,;:])', r'\1', UN.sub(r'\1', re.sub(r'  +', ' ', z.replace('{CODE}', k))))).strip(); c['desc'] = {'2': '\n'.join('<p>%s</p>' % f(z) for z in (t[1], t[2], rs) if z), '3': '\n'.join('<p>%s</p>' % f(z) for z in (t[4], t[5], us) if z)}; st['series text'] += 1
        elif p['desc'].get('2') and p['desc'].get('3'):
            old = [p['desc'][l] for l in '23']; new = [renamed(i, l, re.sub(PS[i][0], PS[i][1], html.unescape(html.unescape(z)).replace('\xa0', ' ')) if i in PS else z) for l, z in zip('23', old)]; q = long_text.clean(*new, table=p['name']['2'] + ' ' + ' '.join(' '.join(a) for a in at))  # pid_sub.tsv: the text names the code of a neighbour product
            if not q and new != old: q = [html.unescape(z) for z in new]
            if not q: st['long text as it is'] += 1
            elif min(len(long_text.plain(z)) for z in q) < 150: rep.append('short after cleaning\t%s\t%s' % (i, long_text.plain(q[0]))); st['short after cleaning'] += 1
            else: c['desc'] = {'2': q[0], '3': q[1]}; st['long text without specs'] += 1
        else: rep.append('no text at all\t%s\t%s' % (i, p['name']['2']))
        for l, z in c['desc'].items():
            z = c['desc'][l] = re.sub(r'\bE\s*(?:&amp;|&)\s*F\b', 'E/F', re.sub(r'(?i)\b(WET|TAP)\s*(?:&amp;|&)\s*(DRY|GO)\b', r'\1-\2', z))
            v = re.sub(r'<[^>]+>', ' ', z)
            if re.search(r'[<>&]|\{', v): rep.append('sign\t%s\t%s' % (i, re.search(r'.{0,30}[<>&{].{0,30}', v).group(0)))
        if c['desc'] or at or c['del'] or c['main'] or c['extra']: C[i] = c
    kit_purpose.finish(C, A)   # kit and purpose go to the text, never to the attributes (Vadym 2026-12-21)
    rep += ['functions not paired\t%s' % i for i in func_desc.finish(C, A)]   # "Функции" too, as "Дополнительные функции" (Vadym 2026-12-22)
    json.dump(C, open(W + '/content.json', 'w'), ensure_ascii=False); print(W, len(C), 'cards')
open(sys.argv[2] + '/report.txt', 'w').write('\n'.join(rep)); print(dict(st), collections.Counter(r.split('\t')[0] for r in rep))
