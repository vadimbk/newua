#!/usr/bin/env python3
"""62 cards left after the main pass (data/uk_left62.tsv, checked by the owner): words in UK name / meta_title / meta_description.
Where only the title is old, its product part is taken from the corrected name. Output data/fix62_out.json for apply.php --file."""
import json, re
X = json.load(open('data/c62_prod.json')); out = {}
W = [(r'\b(\d) очки\b', r'\1 вічка'), (r'степлеру', 'степлера'), (r'для КЛУПП\b', 'для клупа'), (r'для клупп(?![а-яіїє])', 'для клупа'), (r'([Кк])лупп', r'\1луп'), (r'([Сс])поттер', r'\1потер'),
     (r'(\d)\s*(?:ход|хід)/хв', r'\1 ходів/хв'), (r'розжареним зубом', 'гартованим зубом'), (r'розжарений зуб', 'гартований зуб'), (r'3-а заточка', 'потрійне заточування'), (r'заточка', 'заточування'),
     (r'\bMT-1 (\d{3})\b', r'MT-1\1'),
     (r'грубої очистки', 'грубого очищення'), (r'\bочистки', 'очищення'), (r'\bчистки', 'чищення')]
CUT = re.compile(r'\s*-?\s*(?:за вигідною ціною|купити за найкращою ціною|купити за найнижчими|- ?купити|- ?Купити)')
def fix(t):
    for a, b in W: t = re.sub(a, b, t)
    return t
for l in open('data/uk_left62.tsv', encoding='utf8'):
    r = l.rstrip('\n').split('\t')
    if not r[0].isdigit(): continue
    c = X[r[0]]['3']; n = fix(c['name']); o = {'name': n}
    for f in ('meta_title', 'meta_description'):
        t = c[f]; m = CUT.search(t)
        if f == 'meta_title' and 'name' not in r[1]: t = n + (t[m.start():] if m else '')   # name is already right, title is old
        o[f] = fix(t)
        if len(o[f]) > 255: o[f] = o[f][:255].rsplit(' ', 1)[0].rstrip(' ,;-|')
    o = {f: {'old': c[f], 'new': v} for f, v in o.items() if v != c[f]}
    if o: out[r[0] + '/3'] = o
json.dump(out, open('data/fix62_out.json', 'w'), ensure_ascii=False)
print('cards', len(out), {f: sum(f in o for o in out.values()) for f in ('name', 'meta_title', 'meta_description')})
import difflib
for k, o in out.items():
    for f, v in o.items():
        a, b = v['old'].split(), v['new'].split()
        print(k[:-2], f[-5:], '; '.join('%s > %s' % (' '.join(a[i:j]), ' '.join(b[p:q])) for op, i, j, p, q in difflib.SequenceMatcher(None, a, b).get_opcodes() if op != 'equal')[:200])
