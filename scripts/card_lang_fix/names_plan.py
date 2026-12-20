#!/usr/bin/env python3
"""Build data/desc_words/plan_<ls|prod>.json = [[product_id, field, old, new, language_id], ...]: look-alike letters of the other alphabet in all Ukrainian texts and
in Russian names and titles, hand-checked name corrections (names_rules.py); the corrected Ukrainian text then goes through desc_plan.py again.
Usage: names_plan.py <ls|prod> <dump.jsonl of desc_dump.php> <forms.pkl of hunspell_forms.py>"""
import json, re, sys, os, collections, pickle, multiprocessing as mp
import desc_plan as d, names_rules as n, lang
H = os.path.dirname(os.path.abspath(__file__)); UKF = ('name', 'meta_title', 'meta_description', 'description', 'tag'); RUF = ('name', 'meta_title', 'meta_description')
low = lambda s: re.sub(n.AP, "'", s).lower()
def card(a):
    p, r, u = a; out = []
    rn, un = d.plain(r.get('name')), d.plain(u.get('name')); rt = ' '.join(d.plain(r.get(f)) for f in d.F)
    for l, j, F, other in ((3, u, UKF, rn), (2, r, RUF + ('description',), un)):
        for f in F:
            o = j.get(f) or ''
            if not o: continue
            x = []
            for i, s in enumerate(d.TAG.split(o)):
                if i % 2 == 0 and s:
                    if l == 3:
                        s = n.rules(n.letters(s, 3, UKW.__contains__), 3, rt if f == 'description' else other)
                        if f == 'tag': s = d.words_fix(s, M)
                        else:
                            for _ in (1, 2): s = d.words_fix(d.rules(s, rt, f != 'description'), M)
                    else:
                        if f in RUF: s = n.letters(s, 2, RUW.__contains__)
                        s = n.rules(d.words_fix(s, n.RU), 2, other)
                x.append(s)
            t = ''.join(x)
            if f not in ('description', 'tag') and len(t) > 255: t = re.sub(r'[\s,;:(/&-]+\S*$', '', t[:256])
            if t != o: out.append([p, f, o, t, l])
    return out
if __name__ == '__main__':
    site, dump, forms = sys.argv[1:4]; M = json.load(open(H + '/desc_words_map.json')); D = pickle.load(open(forms, 'rb')); C = {2: collections.defaultdict(dict), 3: collections.defaultdict(dict)}; V = {2: collections.Counter(), 3: collections.Counter()}
    for l in open(dump, encoding='utf8'):
        j = json.loads(l); k = int(j['language_id']); C[k][int(j['product_id'])] = j
        V[k].update({low(w) for f in d.F for w in d.W.findall(d.plain(j[f])) if not re.search('[A-Za-z]', w)})
    UKW = D['uk'] | {w for w, c in V[3].items() if c > 1}; RUW = {w for w in D['ru']} | {w for w, c in V[2].items() if c > 1}
    with mp.Pool(6) as pool: P = [x for c in pool.imap(card, ((p, C[2].get(p, {}), C[3].get(p, {})) for p in sorted(C[2].keys() | C[3].keys())), 400) for x in c]
    json.dump(P, open(f'{H}/data/desc_words/plan_{site}.json', 'w'), ensure_ascii=False)
    print(site, 'plan', len(P), dict(collections.Counter((x[4], x[1]) for x in P)), 'cards', len({x[0] for x in P}))
