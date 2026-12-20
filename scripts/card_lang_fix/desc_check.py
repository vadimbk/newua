#!/usr/bin/env python3
"""Independent check of data/desc_words/plan_<site>.json: tags, attributes, entities, digits and Latin text must be unchanged, no Russian letters may appear,
no unescaped quote or bracket may be added. Usage: desc_check.py <ls|prod>"""
import json, re, sys, os, html, collections
D = os.path.dirname(os.path.abspath(__file__)) + '/data/desc_words/'
P = json.load(open(D + f'plan_{sys.argv[1]}.json')); bad = collections.defaultdict(list)
raw = lambda s: html.unescape(html.unescape(s))
cut = 0; OK = ('HEX', 'PoE', 'CCA', 'FatMax', 'gul')
for p, f, o, n, *l in P:
    l = l[0] if l else 3; k = f'{p}/{l}/{f}'
    if f != 'description' and len(o) > 240 and len(n) > 225:  # the tail may have been cut at 255: compare the common part
        m = len(re.findall(r'\S+', n)); x = o
        o = ' '.join(re.findall(r'\S+', o)[:m]); n = ' '.join(re.findall(r'\S+', n)); cut += o != ' '.join(x.split())
    a, b = raw(o), raw(n)
    if re.findall(r'</?[a-zA-Z!][^>]*>', a) != re.findall(r'</?[a-zA-Z!][^>]*>', b): bad['tags'].append(k)
    a, b = (re.sub(r'</?[a-zA-Z!][^>]*>', ' ', x) for x in (a, b))
    # an apostrophe may disappear together with a wrong word, every other entity and quote must stay
    e = lambda t: collections.Counter(x for x in re.findall(r'&(?:amp;)*#?\w+;', t) if not re.search('39|rsquo|apos', x))
    if e(o) != e(n): bad['entities'].append(k)
    if re.findall(r'\d+', a) != re.findall(r'\d+', b): bad['digits'].append(k)
    c = lambda t: [w for w in re.findall(r'[A-Za-zА-Яа-яіїєґёІЇЄҐЁ]{2,}', t) if re.fullmatch('[A-Za-z]+', w)]   # whole Latin words only
    if [x for x in c(b) if x not in OK] != [x for x in c(a) if x not in OK]: bad['latin'].append(k)  # names that were typed in Cyrillic
    if l == 3 and len(re.findall('[ыэёъЫЭЁЪ]', b)) > len(re.findall('[ыэёъЫЭЁЪ]', a)): bad['ru letters'].append(k)
    if collections.Counter(re.findall('["<>\u00ab\u00bb\u2013\u2014\u2018]', b)) != collections.Counter(re.findall('["<>\u00ab\u00bb\u2013\u2014\u2018]', a)): bad['quotes'].append(k)
    if '  ' in b and '  ' not in a: bad['double space'].append(k)
    if f not in ('description', 'tag') and len(n) > 255: bad['too long'].append(k)
    if abs(len(b) - len(a)) > max(40, len(a) * .1): bad['length'].append(k)
print(sys.argv[1], 'fields', len(P), 'cut at 255', cut, 'problems', {k: (len(v), v[:6]) for k, v in bad.items()} or 'none')
sys.exit(1 if bad else 0)
