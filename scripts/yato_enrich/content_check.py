#!/usr/bin/env python3
"""content_check.py <work dir> ..: final texts of content.json against the attributes of the same card (numbers), language, leftovers"""
import collections, json, re, sys
n = collections.Counter(); O = []
F = lambda t: [float(x.replace(',', '.')) for x in re.findall(r'(?<![\w])\d+(?:[.,]\d+)?', t)]
for W in sys.argv[1:]:
    C = json.load(open(W + '/content.json')); A = json.load(open(W + '/before_ls_dump.json'))
    for p, c in C.items():
        if not c['desc']: continue
        for l in '23':
            d = re.sub('<[^>]+>', ' ', c['desc'][l]); n['texts'] += 1
            if re.search(r'\{|\}|&|<|>', d): O.append((p, 'sign', d[:60]))
            if re.search('[\u0456\u0457\u0454\u0491]' if l == '2' else '[\u044b\u044d\u044a\u0451]', d): O.append((p, 'lang' + l, re.search('\\S*[\u0456\u0457\u0454\u0491\u044b\u044d\u044a\u0451]\\S*', d).group(0)))
            if re.search(r'\b(\w{4,}) \1\b', d, re.I): O.append((p, 'double', re.search(r'\b(\w{4,}) \1\b', d, re.I).group(0)))
            if len(d) < 150: O.append((p, 'short', d))
        h = F(' '.join(a[2] for a in c['attrs']) + ' ' + A[p]['name']['2'] + ' ' + re.sub('<[^>]+>|&[a-z#0-9]+;', ' ', A[p]['desc']['2'])); d = re.sub('<[^>]+>', ' ', c['desc']['2']); d = re.sub(r'(?:YT|YG|VOREL|FLO|FALA|LUND|STHOR|STEELY)[ -]\S+', ' ', d)
        b = [x for x in F(d) if x > 12 and not any(abs(x * m - i) <= .035 * max(i, .01) for i in h for m in (1, 10, .1, 1000, .001, 25.4, 1 / 25.4))]
        if b: O.append((p, 'number', '%s | %s' % (b, A[p]['name']['2'][:70])))
c = collections.Counter(o[1] for o in O); print(dict(n), dict(c)); open(sys.argv[1] + '/content_check.tsv', 'w').write('\n'.join('\t'.join(o) for o in O))
