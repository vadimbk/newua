#!/usr/bin/env python3
"""Print the AI Studio answers for the tag words next to the translation learned from correct cards. Writes data/tags/map.json (changes only)."""
import json, os, re
D = os.path.dirname(os.path.abspath(__file__)) + '/data/tags/'
W = json.load(open(D + 'words.json')); A = json.load(open(D + 'answers.json'))
fix = json.load(open(D + 'fix.json')) if os.path.exists(D + 'fix.json') else {}  # manual corrections "ru-uk:word": "word"
M = {'ru-uk': {}, 'uk-ru': {}}; miss = []
for x in W:
    a = A.get(x['id'])
    if not a or a['w'] != x['w']: miss.append(x['w']); continue
    t = fix.get(x['dir'] + ':' + x['w'], a['t']); bad = re.search('[ыэёъ]' if x['dir'] == 'ru-uk' else '[іїєґ]', t) or not t or '<' in t
    learned = next((p for p, n in x['pair'] if p != x['w']), '')
    if t != x['w']: M[x['dir']][x['w']] = t
    print('%s %s %d %s -> %s%s%s' % ('BAD' if bad else '   ', x['dir'], x['n'], x['w'], t if t != x['w'] else '=', '  [learned ' + learned + ']' if learned and learned != t else '', '  !sure-wrong but unchanged' if x['sure'] and t == x['w'] else ''))
json.dump(M, open(D + 'map.json', 'w'), ensure_ascii=False, indent=0)
print('missing', len(miss), miss[:10], 'map', {k: len(v) for k, v in M.items()})
