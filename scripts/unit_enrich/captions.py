#!/usr/bin/env python3
"""captions.py <dir> <db>: last step: headings of spec lists that have no list under them any more are removed from the texts of the plan."""
import json, re, sys, os
D, DB = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__))
exec(compile(open(f'{HERE}/dedupe.py').read().split('n = collections.Counter(); LOG')[0], 'd', 'exec'))
W = r'(?:(?:общие |основные |технические |загальні |основні |технічні )?(?:характеристики|параметры|параметри|функциональные возможности|функціональні можливості|функции измерений|функції вимірювань)|номинальные параметры|диапазоны измерений|діапазони вимірювань)(?![^<]*\d+ ?(?:В|А|Ом|мм|г))[^<.]{0,70}?'
TAG = r'(?:\s|&nbsp;|\u200b|<br\s*/?>|</?(?:strong|b|p|span|div|em)[^>]*>)*'
RX = re.compile(r'(?<=>)\s*' + W + r':?\s*(?=' + TAG + r'(?:$|<h\d|' + W + r':?\s*<))|^\s*' + W + r':?\s*(?=' + TAG + r'(?:$|<h\d))', re.I)
n = 0
for pid, x in A.items():
    c = P['cards'].get(pid); d = (c['desc'] if c and c['desc'] else None) or {l: x['d'][l]['description'] for l in '23'}; o = dict(d); r = {}
    for l in '23':
        t = d[l]
        if pid == '163': t = re.sub(r'<h2>[^<]*UT325:?\s*</h2>\s*</td>\s*</tr>\s*</tbody>\s*</table>', '', t)
        while True:
            z = tidy(RX.sub('', t)); z = re.sub(r'<(strong|b|span|div|em)[^>]*>(?:\s|&nbsp;|\u200b)*</\1>', '', z); z = re.sub(r'(?:<br\s*/?>\s*){3,}', '<br /><br />', z); z = re.sub(r'(?:<br\s*/?>|\s|&nbsp;)+$', '', z)
            if z == t: break
            t = z
        r[l] = t
    if any(un(r[l]) != un(x['d'][l]['description']) for l in '23') or c and c['desc']:
        if r != {l: x['d'][l]['description'] for l in '23'}:
            if not c: c = P['cards'][pid] = {'before': P['states'][pid], 'desc': {}, 'attrs': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
            c['desc'] = r; n += r != o
json.dump(P, open(f'{D}/plan_{DB}.json', 'w'), ensure_ascii=False); print('texts with headings removed', n)
