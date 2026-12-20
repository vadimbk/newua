#!/usr/bin/env python3
"""Build data/desc_words/plan_<ls|prod>.json for words that mix Latin and Cyrillic letters (mix_rules.py), all text fields of both languages.
Usage: mix_plan.py <ls|prod> <dump.jsonl of desc_dump.php> <forms.pkl of hunspell_forms.py>"""
import json, re, sys, os, collections, pickle
import desc_plan as d, mix_rules as m
H = os.path.dirname(os.path.abspath(__file__)); F = ('name', 'meta_title', 'meta_description', 'description', 'tag')
site, dump, forms = sys.argv[1:4]; D = pickle.load(open(forms, 'rb')); K = {2: D['ru'].__contains__, 3: D['uk'].__contains__}; P = []; left = collections.Counter()
for line in open(dump, encoding='utf8'):
    j = json.loads(line); p, l = int(j['product_id']), int(j['language_id'])
    for f in F:
        o = j.get(f) or ''
        if not o: continue
        x = d.TAG.split(o); n = 0
        for i in range(0, len(x), 2): x[i], c = m.fix(x[i], l, K[l]); n += c
        for i in range(0, len(x), 2):
            if n > 2: x[i] = m.whole(x[i], l)
            x[i] = m.three(x[i])
        t = ''.join(x)
        if f not in ('description', 'tag') and len(t) > 255: t = re.sub(r'[\s,;:(/&-]+\S*$', '', t[:256])
        if t != o: P.append([p, f, o, t, l])
        left.update(w for i in range(0, len(x), 2) for w in m.WORD.findall(x[i]) if w[0] != '&' and re.search('[A-Za-z]', w) and re.search('[%s]' % m.CY, w))
os.makedirs(H + '/data/desc_words', exist_ok=True); json.dump(P, open(f'{H}/data/desc_words/plan_{site}.json', 'w'), ensure_ascii=False)
print(site, 'plan', len(P), dict(collections.Counter((x[4], x[1]) for x in P)), 'cards', len({x[0] for x in P}))
print('left mixed', ' '.join(f'{w}:{c}' for w, c in left.most_common()))
