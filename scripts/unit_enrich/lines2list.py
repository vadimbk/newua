#!/usr/bin/env python3
"""lines2list.py <dir> <db> [texts.json texts_uk.tsv]: before dedupe.py / move_rest.py: spec lines divided by <br> or <p> become lists,
so the next steps see them; short texts for cards whose text was only a list of specs are put in front."""
import json, re, sys, html, os
D, DB = sys.argv[1:3]; P = json.load(open(f'{D}/plan_{DB}.json')); A = json.load(open(f'{D}/cards_{DB}.json')); P['cards'] = P['cards'] or {}
un = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)).replace('\xa0', ' ')).strip()
BR = r'(?:<br\s*/?>|</?p[^>]*>)'
def conv(t):
    p = re.split(r'(<br\s*/?>|</?p(?:\s[^>]*)?>)', t, flags=re.I); out = []; run = []
    def flush():
        if len(run) > 1 or run and re.match(r'^[-\u2022*\u2013]', run[0][1]): out.append('<ul>\n' + ''.join('<li>' + re.sub(r'^[-\u2022*\u2013]\s*', '', un(z[1])).replace('<', '&lt;') + '</li>\n' for z in run) + '</ul>')
        else: out.extend(z[0] for z in run)
        run.clear()
    k = 0; n = 0
    while k < len(p):
        s = p[k]; w = un(s)
        if re.fullmatch(BR, s, re.I):
            if not run: out.append(s)
            else: run[-1] = (run[-1][0] + s, run[-1][1])
            k += 1; continue
        if not w:
            if run: run[-1] = (run[-1][0] + s, run[-1][1])
            else: out.append(s)
            k += 1; continue
        if not re.search(r'<(?:li|ul|ol|table|tr|td|h\d|div|img|iframe|a)\b|</(?:li|ul|ol|table|tr|td|h\d|div)', s, re.I) and len(w) < 170 and (re.match(r'^[-\u2022*\u2013]\s*\S', w) or re.match(r'^[^:.]{3,55}: ?\S', w) and not re.search(r'[.!?] [А-ЯІЇЄ]', w)): run.append((s, w)); n += 1
        else: flush(); out.append(s)
        k += 1
    flush(); r = ''.join(out); r = re.sub(r'<p[^>]*>\s*(<ul>.*?</ul>)\s*(?:</p>)?', r'\1', r, flags=re.S)
    if len(re.findall(r'<p[ >]', r)) != len(re.findall('</p>', r)): r = re.sub(r'</p>\s*(?=</p>|<ul)', '', r)
    return r, n
li = lambda t: len(re.findall(r'<li[ >]', t)); m = 0; bad = []
T = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}; U = dict(l.rstrip('\n').split('\t') for l in open(sys.argv[4]) if re.match(r'^\d+\t', l)) if len(sys.argv) > 4 else {}
for pid, x in A.items():
    o = [x['d'][l]['description'] for l in '23']; (r, n1), (u, n2) = conv(o[0]), conv(o[1])
    if not n1 or li(r) != li(u): 
        if n1: bad.append(pid)
        r, u = o
    if pid in T: r, u = f'<p>{T[pid]}</p>\n' + r, f'<p>{U[pid]}</p>\n' + u
    if (r, u) != tuple(o):
        P['cards'][pid] = {'before': P['states'][pid], 'desc': {'2': r, '3': u}, 'attrs': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}; m += 1
json.dump(P, open(f'{D}/plan_{DB}.json', 'w'), ensure_ascii=False); print(m, 'texts', len(bad), 'left as they are (RU and UK differ):', bad[:12])
