#!/usr/bin/env python3
"""After tags_apply.php: every change must be exactly the word map; count wrong-language words left in the live tags.
Usage: tags_check.py <backup.json> <dump.jsonl>"""
import json, sys, re, collections, os
import lang
D = os.path.dirname(os.path.abspath(__file__)) + '/data/tags/'
U = json.load(open(sys.argv[1])); now = {}
for l in open(sys.argv[2], encoding='utf8'):
    j = json.loads(l); now[(int(j['id']), 3)] = j['ut']; now[(int(j['id']), 2)] = j['rt']
bad = sum(now.get((p, l)) != n for p, l, o, n in U)
sep = sum(len(o.split(',')) != len(n.split(',')) for p, l, o, n in U if o and f'{p}/{l}' not in json.load(open(D + 'full.json')))
nums = sum(re.findall(r'[0-9A-Za-z]+', o) != re.findall(r'[0-9A-Za-z]+', n) for p, l, o, n in U if f'{p}/{l}' not in json.load(open(D + 'full.json')))
m = lang.load(); left = collections.Counter(w for (p, l), t in now.items() if l == 3 for w in set(lang.words(t)) if m.get(w) == 'ru' or (lang.RU.search(w) and not lang.UK.search(w)))
lr = collections.Counter(w for (p, l), t in now.items() if l == 2 for w in set(lang.words(t)) if m.get(w) == 'uk' or (lang.UK.search(w) and not lang.RU.search(w)))
print('changed', len(U), '| not stored as planned', bad, '| comma count changed', sep, '| latin or digits changed', nums, '| RU words left in UK tags', len(left), sum(left.values()), '| UK words left in RU tags', len(lr), sum(lr.values()))
if '-v' in sys.argv: print(left.most_common(60)); print(lr.most_common(40))
sys.exit(1 if bad or nums else 0)
