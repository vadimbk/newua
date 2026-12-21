#!/usr/bin/env python3
"""text_check.py <work dir>: scripts-only check of the written texts against the facts of their prompt: unknown numbers and model codes, RU/UK numbers,
length, stop words (stop_words.tsv), mixed alphabets. No model is asked. Prints the finds."""
import collections, glob, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); Q = {}
for f in glob.glob(W + '/txt/tr_in_*.txt'):
    for b in open(f, encoding='utf-8').read().split('\nProducts:\n')[1].split('### ')[1:]: Q[b.split('\n')[0].strip()] = b
F = json.load(open(W + '/final_attrs.json')); N = lambda s: {float(x) for x in re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d)', '.', s))}
BAD = {'ru': [], 'uk': []}
for l in open(H + '/stop_words.tsv', encoding='utf-8'):
    if l.strip() and l[0] != '#': a, b = l.rstrip('\n').split('\t')[:2]; BAD[a].append(b)
CY = '[\u0410-\u044f\u0406\u0456\u0407\u0457\u0404\u0454\u0490\u0491]'; c = collections.Counter(); O = []; seen = set()
for f in sorted(glob.glob(W + '/txt/tr_raw_*.txt')):
    for l in open(f, encoding='utf-8'):
        x = l.rstrip('\n').split('\t')
        if len(x) != 5: O.append('FIELDS %s %s' % (f, l[:80])); continue
        p, r, u = x[0], x[1] + ' ' + x[2], x[3] + ' ' + x[4]; seen.add(p); q = Q.get(p)
        if not q: O.append('UNKNOWN ID ' + p); continue
        src = q + ' ' + ' '.join(y[3] for y in F.get(p, []))
        def say(k, m): O.append('%s %s %s' % (k, p, m)); c.update([k])
        code = r'\b[A-Z0-9]*[A-Z][A-Z0-9]*-[A-Z0-9.-]*\d[A-Z0-9.-]*\b'; K = lambda s: re.sub('[^A-Z0-9]', '', s.upper().translate(str.maketrans('\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425', 'ABEKMHOPCTX')))
        z = [m for m in set(re.findall(code, r) + re.findall(code, u)) if K(m) not in K(src)]
        if z: say('CODE', z)
        t, t2 = re.sub(code, ' ', r), re.sub(code, ' ', u); d = {n for n in N(t) if n not in N(src) and n * 1000 not in N(src) and n / 10 not in N(src) and n > 2}
        if d: say('NUMBER', [t[max(0, t.replace(',', '.').find('%g' % n) - 40):][:70] for n in d])
        if N(t) != N(t2): say('RU/UK', '%s %s' % (sorted(N(t)), sorted(N(t2))))
        if not 190 <= len(r) <= 700: say('LENGTH', len(r))
        for k, s in (('ru', r), ('uk', u)):
            for b in BAD[k]:
                for i in re.finditer(b, s, re.I): say('WORD ' + k, s[max(0, i.start() - 30):i.end() + 30])
            m = [w for w in re.findall(r'\w+', s) if re.search('[A-Za-z]', w) and re.search(CY, w)]
            if m: say('MIXED', m)
        if re.search('[\u044b\u044d\u044a\u0451]', u, re.I): say('RU IN UK', re.findall('\\w*[\u044b\u044d\u044a\u0451]\\w*', u, re.I)[:4])
        if re.search('[\u0456\u0457\u0454\u0491]', r, re.I): say('UK IN RU', re.findall('\\w*[\u0456\u0457\u0454\u0491]\\w*', r, re.I)[:4])
        if re.search('[\u2013\u2014\u00ab\u00bb\u201c\u201d\u2018\u2019\u2026]', r + u): say('TYPOGRAPHY', '')
print(dict(c), len(seen), 'texts, missing', len(set(Q) - seen)); open(W + '/text_check.txt', 'w').write('\n'.join(O))
