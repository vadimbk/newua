#!/usr/bin/env python3
"""Review and check of plan_<site>.json made by mix_plan.py: prints every distinct change that is more than a swap of look-alike letters, and with -a all of them.
Usage: mix_diff.py <ls|prod> [-a]"""
import json, re, sys, os, html, collections, difflib
import mix_rules as m
P = json.load(open(os.path.dirname(os.path.abspath(__file__)) + f'/data/desc_words/plan_{sys.argv[1]}.json'))
sk = lambda t: t.translate(str.maketrans('асеорхуіАВСЕНКМОРТХІУїЗ', 'aceopxyiABCEHKMOPTXIYï3')); C = collections.Counter(); E = {}; same = 0; tags = 0
raw = lambda s: html.unescape(html.unescape(s))
for p, f, o, n, l in P:
    if re.findall(r'<[^>]*>', raw(o)) != re.findall(r'<[^>]*>', raw(n)): tags += 1
    a, b = re.findall(r'\s+|[^\s<>]+|[<>]', raw(o)), re.findall(r'\s+|[^\s<>]+|[<>]', raw(n))
    if sk(o) == sk(n):
        same += 1
        if '-a' not in sys.argv: continue
    for t, i, j, u, v in difflib.SequenceMatcher(None, a, b, False).get_opcodes() if len(a) != len(b) else (('replace', i, i + 1, i, i + 1) for i in range(len(a)) if a[i] != b[i]):
        x, y = ''.join(a[i:j]), ''.join(b[u:v])
        if t != 'equal' and x != y and ('-a' in sys.argv or sk(x) != sk(y)): C[(l, x, y)] += 1; E.setdefault((l, x, y), f'{p}/{f} ' + ''.join(a[max(0, i - 4):j + 4]).replace('\n', ' '))
print(sys.argv[1], 'fields', len(P), 'only look-alike letters', same, 'html tags changed', tags, 'distinct', len(C))
for (l, x, y), c in C.most_common(): print(f'{l} {x} > {y} {c} [{E[(l, x, y)]}]')
