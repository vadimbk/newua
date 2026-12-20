#!/usr/bin/env python3
"""Check AI Studio answers for single words (tr_raw_tags_* -> data/tags, tr_raw_dw_* -> data/desc_words). Usage: tags_accept.py <tr_raw file>; exit 3 = foreign or cut answer."""
import re, sys, json, os
D = os.path.dirname(os.path.abspath(__file__)); PP = re.compile(r'<p id="([uw]\d+)"[^>]*>(.*?)</p>', re.S)
f = sys.argv[1]; want = PP.findall(open(f.replace('tr_raw_', 'tr_in_'), encoding='utf8').read().split('\n\n', 1)[1]); got = PP.findall(open(f, encoding='utf8').read())
if [i for i, _ in want] != [i for i, _ in got]: print('IDS DIFFER', os.path.basename(f), len(want), len(got)); sys.exit(3)
p = D + ('/data/desc_words' if 'tr_raw_dw_' in f else '/data/tags') + '/answers.json'; a = json.load(open(p)) if os.path.exists(p) else {}
for (i, w), (_, t) in zip(want, got): a[i] = {'w': w, 't': t.strip().lower().replace(chr(0x2019), "'").replace(chr(0x2bc), "'")}
json.dump(a, open(p, 'w'), ensure_ascii=False, indent=0); print(os.path.basename(f), 'ok', len(got), 'total', len(a))
