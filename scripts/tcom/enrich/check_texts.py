#!/usr/bin/env python3
"""check_texts.py <out dir>: checks of the LLM texts (texts.json of every llm/bNN batch and of <out>/texts.json) against the jobs:
missing answers, tags other than p/strong, typographic signs, advertising words, "наявність"/"повинн", wrong-language letters,
RU/UK length out of balance, numbers of the text that are attribute values of the job. Prints one line per finding. No LLM."""
import glob, json, os, re, sys
OUT = sys.argv[1]
T, J = {}, {}
for d in sorted(glob.glob(os.path.join(OUT, 'llm', 'b*'))):
    J.update(json.load(open(d + '/jobs.json')))
    if os.path.exists(d + '/texts.json'): T.update(json.load(open(d + '/texts.json')))
BAD = re.compile('[\u00ab\u00bb\u201c\u201d\u201e\u2019\u2013\u2014\u2026]')
ADV = re.compile(r'\bлучш|найкращ|незаменим|незамінн|высокое качество|високу якість|висока якість|отличный выбор|чудовий вибір|купить|купити|магазин|цена|ціна|доставк', re.I)
n = 0
for k, j in J.items():
    t = T.get(k)
    if not t: print('MISSING', k); n += 1; continue
    ru, uk = t.get('ru', ''), t.get('uk', '')
    for l, x in (('ru', ru), ('uk', uk)):
        p = []
        if re.search(r'<(?!/?(p|strong)>)', x): p.append('tags')
        if BAD.search(x): p.append('typographic')
        if ADV.search(x): p.append('advert:' + ADV.search(x).group(0))
        if re.search(r'наявн|повинн', x, re.I): p.append('banned word')
        if l == 'ru' and re.search('[іїєґ]', x, re.I): p.append('UK letters in RU')
        if l == 'uk' and re.search('[ыэъё]', x, re.I): p.append('RU letters in UK')
        if not x.strip(): p.append('empty')
        vals = {v for a in j.get('characteristics_ru (shown in the table, do not repeat their values)', []) for v in re.findall(r'\d+(?:[.,]\d+)?', a.split(':', 1)[-1]) if len(v) > 1 or v not in '0123456789'}
        nums = [v for v in re.findall(r'(?<![\w.-])\d+(?:[.,]\d+)?(?![\w.-]*\d)(?!\s*(?:-?(?:й|я|е|го|х|ти|ми)\b))', re.sub(r'<[^>]+>', ' ', x)) if v in vals]
        if nums: p.append('values ' + ','.join(sorted(set(nums))))
        if p: print(l.upper(), k, '|', '; '.join(p)); n += 1
    if ru and uk and not 0.75 < len(uk) / len(ru) < 1.35: print('LENGTH', k, len(ru), len(uk)); n += 1
print(len(J), 'jobs,', len(T), 'answers,', n, 'findings')
