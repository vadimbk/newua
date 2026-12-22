#!/usr/bin/env python3
"""fix_texts.py <llm dir> <out texts.json> [manual.tsv] [--dry]: merge the answers of all batches (b*/texts.json; a redo folder bNNr
overrides bNN) and clean them by script, no LLM:
  - sentences that promise single items of a set can be bought ("можно докупить отдельно") are cut (supplier promise, not ours);
  - (a rule cutting sentences about the material was tried 2026-12-22 and dropped: it removed other facts of the same sentence);
  - manual.tsv: job key (or * for all)<TAB>field<TAB>old (or re:<regex>)<TAB>new, replacements read by hand.
Prints counts; with --dry writes nothing."""
import glob, json, os, re, sys

D, OUT = sys.argv[1], sys.argv[2]
MAN = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else None
DRY = '--dry' in sys.argv
T, J = {}, {}
for d in sorted(glob.glob(os.path.join(D, 'b*'))):
    if not os.path.exists(d + '/texts.json'):
        continue
    j = json.load(open(d + '/jobs.json')); t = json.load(open(d + '/texts.json'))
    J.update(j)
    T.update({k: v for k, v in t.items() if k in j})
BUY = {'ru': re.compile(r'[^.<>]*докупить отдельно[^.<>]*\.\s*', re.I), 'uk': re.compile(r'[^.<>]*докупити окремо[^.<>]*\.\s*', re.I)}
MAT = {'ru': re.compile(r'(?:^|(?<=[.>]))\s*[^.<>]{0,60}\b(?:изготовлен|выполнен|сделан|произведен)\w*\s+из\s+[^.<>]{0,70}?стал\w*[^.<>]{0,40}\.\s*', re.I),
       'uk': re.compile(r'(?:^|(?<=[.>]))\s*[^.<>]{0,60}\b(?:виготовлен|виконан|зроблен)\w*\s+(?:з|із|зі)\s+[^.<>]{0,70}?стал\w*[^.<>]{0,40}\.\s*', re.I)}
n = {'buy': 0, 'manual': 0, 'empty p': 0}
for k, t in T.items():
    has_mat = any(c.split(':')[0].strip().startswith('Материал') for c in J[k].get('characteristics_ru (already shown in the table, do not repeat)', []))
    for f in ('ru', 'uk'):
        s = t[f].replace('&quot;', '"').replace('&#39;', "'")
        s2 = BUY[f].sub('', s); n['buy'] += s2 != s; s = s2
        s2 = re.sub(r'<p>\s*</p>', '', s); n['empty p'] += s2 != s; s = s2
        t[f] = re.sub(r'\s+</p>', '</p>', re.sub(r'<p>\s+', '<p>', s)).strip()
if MAN and os.path.exists(MAN):
    for l in open(MAN, encoding='utf-8'):
        if l.startswith('#') or l.count('\t') < 3:
            continue
        k, f, a, b = l.rstrip('\n').split('\t')[:4]
        keys = list(T) if k == '*' else [k]
        hit = 0
        for kk in keys:
            if kk not in T:
                continue
            old = T[kk][f]
            new = re.sub(a[3:], b, old) if a.startswith('re:') else old.replace(a, b)
            if new != old:
                T[kk][f] = new; hit += 1
        n['manual'] += hit
        if not hit:
            print('manual fix not applied:', k[:60], f, a[:50])
print(len(T), 'answers of', len(J), 'jobs;', n)
if not DRY:
    json.dump(T, open(OUT, 'w'), ensure_ascii=False, indent=0)
