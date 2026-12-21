#!/usr/bin/env python3
"""txt_check.py <txt dir>: script checks of part_NN.out.tsv against part_NN.txt and index.json; one line per finding: S, kind, detail"""
import collections, glob, json, re, sys
D = sys.argv[1]; I = json.load(open(D + '/index.json')); B = {}; O = {}; bad = []
for f in glob.glob(D + '/part_??.txt'):
    for b in re.split(r'^### ', open(f, encoding='utf-8').read(), flags=re.M)[1:]: B[b.split('\n', 1)[0].strip()] = b
for f in sorted(glob.glob(D + '/part_??.out.tsv')):
    for l in open(f, encoding='utf-8'):
        r = l.rstrip('\n').split('\t')
        if len(r) != 7 or r[0] not in I: bad.append((r[0], 'fields', '%d %s' % (len(r), f))); continue
        if r[0] in O: bad.append((r[0], 'twice', f))
        O[r[0]] = r
WORDS = {'ru': r'\u0451|\bкупить|\bкупите|наш\w* магазин|магазин\w*\b|доставк|налич|\bцена|гаранти|лучш\w+|идеальн|уникальн|профессионалов и любителей|незаменим|toya|польск|китай|росси', 'uk': r'\bкупити|\bкупуйте|магазин\w*\b|доставк|наявн|\bціна|гаранті|найкращ|ідеальн|унікальн|незамінн|toya|польськ|китай|росі|повинн|\bприймати участь|\bявляється|слідуюч|\bнаступн\w+ (?:розмір|модел)|любий|\bвиток|\bключ[іи]в\b(?<!ключів)'}
OVER = r'не гнется|не ломается|никогда|любых услови|любой нагруз|100 ?%|абсолютно|полностью исключ|не ржаве|вечн|навсегда|без малейш'
num = lambda t: re.findall(r'\d+(?:[.,/]\d+)?', t)
for s, r in O.items():
    x, r1, r2, rs, u1, u2, us = r; b = B[s]; T = I[s]['tokens']; ru, uk = ' '.join((r1, r2, rs)), ' '.join((u1, u2, us))
    if r1.count('{CODE}') != 1 or u1.count('{CODE}') != 1 or '{CODE}' in r2 + rs + u2 + us: bad.append((s, 'code', ''))
    t1, t2 = re.findall(r'\{(\w+)\}', rs), re.findall(r'\{(\w+)\}', us)
    if sorted(t1) != sorted(t2) or any(not t.isdigit() or not 1 <= int(t) <= len(T) for t in t1): bad.append((s, 'tokens', '%s %s of %d' % (t1, t2, len(T))))
    if re.search(r'\{(?!CODE)', r1 + r2 + u1 + u2): bad.append((s, 'token in R1/R2', ''))
    if (rs == '-') != (us == '-'): bad.append((s, 'RS/US', ''))
    if re.search('[\u0456\u0457\u0454\u0491]', ru, re.I): bad.append((s, 'uk letters in ru', re.search('\\S*[\u0456\u0457\u0454\u0491]\\S*', ru, re.I).group(0)))
    if re.search('[\u044b\u044d\u044a\u0451]', uk, re.I): bad.append((s, 'ru letters in uk', re.search('\\S*[\u044b\u044d\u044a\u0451]\\S*', uk, re.I).group(0)))
    m = re.search('[<>&\u00ab\u00bb\u201c\u201d\u201e\u2013\u2014\u2026\u2019]|[\u4e00-\u9fff]|[\u0105\u0107\u0119\u0142\u0144\u015b\u017a\u017c]|  |\\*\\*', ru + ' ' + uk)
    if m: bad.append((s, 'char', repr(m.group(0)) + ' ' + (ru + ' ' + uk)[max(0, m.start() - 20):m.end() + 20]))
    for w, t in (('ru', ru), ('uk', uk)):
        for m in re.finditer(WORDS[w], t, re.I): bad.append((s, 'word ' + w, t[max(0, m.start() - 25):m.end() + 25]))
    for m in re.finditer(OVER, ru, re.I): bad.append((s, 'claim', ru[max(0, m.start() - 30):m.end() + 30]))
    have = set(re.sub(',', '.', n) for n in num(b)); w = [n for n in num(ru.replace('{', '\u0001{')) if n.replace(',', '.') not in have and not re.search(r'\{' + n + r'\}', ru)]
    if w: bad.append((s, 'number', ' '.join(w) + ' | ' + ru[:0]))
    a, c = sorted(n.replace('.', ',') for n in num(ru)), sorted(n.replace('.', ',') for n in num(uk))
    if a != c: bad.append((s, 'numbers ru/uk', '%s / %s' % (sorted((collections.Counter(a) - collections.Counter(c)).elements()), sorted((collections.Counter(c) - collections.Counter(a)).elements()))))
    if not 150 <= len(r1 + r2) <= 900: bad.append((s, 'length', str(len(r1 + r2))))
    if any(not re.search(r'[.!]$', t) for t in (r1, r2, u1, u2)): bad.append((s, 'end', ''))
E1 = collections.defaultdict(list)
for s, r in O.items(): E1[r[1].replace('{CODE}', '')].append(s)
for t, L in E1.items():
    if len(L) > 1: bad.append((L[0], 'same R1', ' '.join(L)))
done = {f[-6:-4] for f in glob.glob(D + '/part_??.txt') if glob.glob(f[:-4] + '.out.tsv')}
open(D + '/check.tsv', 'w', encoding='utf-8').write('\n'.join('\t'.join(b) for b in bad)); c = collections.Counter(b[1] for b in bad); print(len(O), 'texts of', len(I), dict(c))
