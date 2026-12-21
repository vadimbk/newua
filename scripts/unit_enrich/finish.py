#!/usr/bin/env python3
"""finish.py <pass dir> <db>: last step after complete.py: hand-made values (finish_attrs.tsv: pid, attribute RU, ru, uk; "+=" appends), single
lines out of the texts (finish_lines.tsv: pid, regex on the RU line, the UK line with the same number goes too), spec headings
without a spec under them: dropped when empty, else "Features"."""
import collections, html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PD, DB = sys.argv[1:3]
A = json.load(open(f'{PD}/cards_{DB}.json')); P = json.load(open(f'{PD}/plan_{DB}.json')); P['cards'] = {}; P['new_attrs'] = {}
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace('\xa0', ' ')).strip()
ALL = collections.defaultdict(list); n = collections.Counter()
for l in open(f'{PD}/all_attrs_{DB}.tsv'): c = l.rstrip('\n').split('\t'); ALL[c[1].strip()].append((int(c[3]), int(c[0]), c[2]))
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f'{HERE}/{f}') if l.strip() and l[0] != '#']
at = collections.defaultdict(list); ln = collections.defaultdict(list)
for q in rd('finish_attrs.tsv'): at[q[0]].append(q[1:])
for p, r in rd('finish_lines.tsv'): ln[p].append(r)
LI = re.compile(r'<li[^>]*>((?:(?!<li\b|</li>).)*)</li>\s*', re.S | re.I)
SP = re.compile(r'характеристик|параметр', re.I); NEW = {'2': 'Особенности', '3': 'Особливості'}
def heads(t, l):
    def f(m):
        x = un(m.group(0)); nx = t[m.end():m.end() + 400].lstrip()
        if not SP.search(x) or len(x) > 120 or re.search('Функциональн|Функціональн', x): return m.group(0)
        if not nx or re.match(r'(?:<br\s*/?>\s*)*<(?:h\d|p><strong)', nx): n['empty heading dropped ' + l] += 1; return ''
        if re.match(r'(?:<br\s*/?>\s*)*<ul', nx): n['heading renamed ' + l] += 1; return m.group(0).replace(html.escape(x, quote=False), NEW[l] + ':') if html.escape(x, quote=False) in m.group(0) else m.group(0)
        return m.group(0)
    return re.sub(r'<(h\d|p)\b[^>]*>(?:(?!</\1>|<li|<h\d).){0,260}</\1>\s*', f, t, flags=re.S)
for p, c in A.items():
    d = {l: html.unescape(c['d'][l]['description']) for l in '23'}; o = dict(d); a = {v['2'][0].strip(): (int(i), v['2'][1], v['3'][1]) for i, v in (c['a'] or {}).items() if '2' in v}; ops = []
    for name, r, u in at.get(p, []):
        i, x, y = a.get(name, (max(ALL[name])[1], '', ''))
        if r[:2] == '+=': r, u = (x + '; ' + r[2:]).strip('; '), (y + '; ' + u[2:]).strip('; ')
        ops.append({'aid': i, 'key': '', 'name': name, 'ru': r, 'uk': u}); a[name] = (i, r, u)
    if p in ln:
        x, y = list(LI.finditer(d['2'])), list(LI.finditer(d['3'])); ix = [i for i, m in enumerate(x) if any(re.search(r, un(m.group(1))) for r in ln[p])]
        if len(x) != len(y): print('lists differ', p)
        else:
            for i in reversed(ix): d['2'] = d['2'][:x[i].start()] + d['2'][x[i].end():]; d['3'] = d['3'][:y[i].start()] + d['3'][y[i].end():]; n['lines out'] += 1
            for l in '23': d[l] = re.sub(r'<ul[^>]*>\s*</ul>\s*', '', d[l])
        if not ix: print('no line', p, ln[p])
    if any(SP.search(un(m)) for m in re.findall(r'<(?:h\d|p)\b.{0,300}', d['2'], re.S)):
        for l in '23': d[l] = heads(d[l], l).strip()
    desc = {l: d[l] for l in '23' if d[l] != o[l]}
    if ops or desc: P['cards'][p] = {'before': P['states'][p], 'desc': desc, 'attrs': ops, 'del': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
json.dump(P, open(f'{PD}/plan_{DB}.json', 'w'), ensure_ascii=False); print(dict(n), len(P['cards']), 'cards')
