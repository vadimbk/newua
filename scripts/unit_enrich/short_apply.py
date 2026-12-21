#!/usr/bin/env python3
"""short_apply.py <data dir> <pass dir> [plan]: check the answers of short_prompts.py; "plan" writes plan_ls.json for unit_enrich.php.
Checks: length, language, quotes, numbers only from the card's data, model names only of the card or its neighbours, banned words, specs
repeated from the table, texts alike between the cards. ok.json: ids that passed; bad.tsv: the rest with the reason. short_fix.tsv: my corrections
(pid, field 1-4, old, new)."""
import json, re, sys, html, glob, os, collections, difflib
D, PD = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); A = json.load(open(f'{PD}/cards_ls.json')); S = json.load(open(f'{D}/txt/ids.json')); F = json.load(open(f'{D}/facts.json'))
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t)))).strip()
def norm(s):
    for a, b in {'\u00ab': '"', '\u00bb': '"', '\u201c': '"', '\u201d': '"', '\u201e': '"', '\u2019': "'", '\u2018': "'", '\u2013': '-', '\u2014': '-', '\u2026': '...', '\xa0': ' '}.items(): s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip()
N = lambda t: {x.replace(',', '.').rstrip('0').rstrip('.') if re.search('[.,]', x) else x for x in re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'(?<=\d) (?=\d{3}(?!\d))', '', t))}
P = {}; 
for f in sorted(glob.glob(f'{D}/txt/tr_in_*.txt')):
    for b in open(f).read().split('Products:\n', 1)[-1].split('### ')[1:]: P[b.split('\n', 1)[0].strip()] = b
FIX = collections.defaultdict(list)
if os.path.exists(f'{HERE}/short_fix.tsv'):
    for l in open(f'{HERE}/short_fix.tsv'):
        c = l.rstrip('\n').split('\t')
        if len(c) == 4: FIX[c[0]].append((int(c[1]), c[2], c[3]))
T = {}
for f in sorted(glob.glob(f'{D}/txt/tr_raw_*.txt')) + sorted(glob.glob(f"{D}/txt/rep*/tr_raw_*.txt")):  # repN: repaired texts win
    for l in open(f):
        c = [norm(x) for x in l.rstrip('\n').split('\t')]
        if c[0] in S and len(c) == 5: T[c[0]] = c[1:]
for p, l in FIX.items():
    for i, a, b in l:
        if p in T:
            if a not in T[p][i - 1]: print('fix not found', p, i, a[:60])
            T[p][i - 1] = T[p][i - 1].replace(a, b)
BAN = re.compile(r'незаменим|незамінн|идеальн|ідеальн|отличн\w+ выбор|чудов\w+ вибор|высочайш|найвищ|широк\w+ спектр|современн\w+ дизайн|сучасн\w+ дизайн|соседн\w+ модел|сусідн\w+ модел|родственн|спорідн|\bявляет|\bявляєт|повинен|повинн|на протязі|при вимірюв|гаранти(?!р)|доставк|магазин|купить|купити|лучший|найкращ|уникальн|унікальн', re.I)
SEEN = json.load(open(f'{D}/txt/reviewed.json')) if os.path.exists(f'{D}/txt/reviewed.json') else []  # read by me, the formal remark is false
bad = []; ok = []; W = {}
for p in S:
    if p not in T: bad.append((p, 'no answer', '')); continue
    r1, r2, u1, u2 = T[p]; r, u = r1 + ' ' + r2, u1 + ' ' + u2; e = []; lo = 340 if 'SIZE: 350' in P[p] else 560
    if not lo <= len(r) <= 1050: e.append(f'length {len(r)}')
    if not lo * .93 <= len(u) <= 1100: e.append(f'uk length {len(u)}')
    if re.search('[іїєґ]', r.lower()): e.append('uk letters in ru')
    if re.search('[ыэъё]', u.lower()): e.append('ru letters in uk')
    x = N(P[p]) | N(re.sub(r'[A-Za-z]+', ' ', P[p])); z = {q for q in N(r) | N(u) if q not in x and float(q) > 4}
    if z: e.append(f'numbers not in the data {sorted(z)}')
    if N(r) != N(u): e.append(f'ru/uk numbers {sorted(N(r) ^ N(u))}')
    m = {re.sub(r'[ \-]', '', q).upper() for q in re.findall(r'\b(?:UTi|UT|LM|UPO|MSO|UDP|UTG|UTD|UTP|UTL|UTS|USG)[\- ]?[A-Z]?\d[\w+\-]*', r + ' ' + u)}; src = re.sub(r'[ \-]', '', P[p]).upper()
    if any(q not in src for q in m): e.append(f'models {sorted(q for q in m if q not in src)}')
    b = BAN.findall(r + ' ' + u)
    if b: e.append('words ' + ', '.join(re.findall(BAN, r + ' ' + u)))
    if '\u00b1' in r or re.search(r'\d+ ?(?:x|\u00d7|\u0445) ?\d+ ?\u043c\u043c', r): e.append('spec in the text')
    if len(re.findall(r'\d+(?:,\d+)? ?(?:В|А|Ом|Гц|мм|г|°C|мА|кГц|МГц|мкФ)\b', r)) > 5: e.append('many numbers')
    if p in SEEN: e = []
    (bad if e else ok).append((p, '; '.join(e), r) if e else p)
Lk = [(p, T[p][0] + ' ' + T[p][1]) for p in T]; near = []
for i in range(len(Lk)):
    a = set(re.findall(r'\w{4,}', Lk[i][1].lower()))
    for j in range(i + 1, len(Lk)):
        b = set(re.findall(r'\w{4,}', Lk[j][1].lower())); s = len(a & b) / max(1, len(a | b))
        if s > .5: near.append((round(s, 2), Lk[i][0], Lk[j][0]))
json.dump(ok, open(f'{D}/txt/ok.json', 'w')); open(f'{D}/txt/bad.tsv', 'w').write(''.join('\t'.join(x) + '\n' for x in bad))
print(len(T), 'answers', len(ok), 'ok', len(bad), 'to check', collections.Counter(re.sub(r"[\d\[].*", '', y) for x in bad for y in x[1].split('; ')).most_common(), 'alike', sorted(near, reverse=True)[:15])
if len(sys.argv) > 3:
    PL = json.load(open(f'{PD}/plan_ls.json')); PL['cards'] = {}; PL['new_attrs'] = {}; E = lambda s: html.escape(s, quote=False)
    for p in ok:
        d = {}
        for l, i in (('2', 0), ('3', 2)):
            o = html.unescape(A[p]['d'][l]['description']); md = re.findall(r'<iframe\b.*?</iframe>|<a\b[^>]*\.pdf"[^>]*>.*?</a>', o, re.S); o = re.sub(r'<li[^>]*>(?:(?!</li>).)*:\s*(?:</?span[^>]*>\s*)*</li>\s*', '', o, flags=re.S); o = re.sub(r'<ul[^>]*>\s*</ul>', '', o); li = re.findall(r'(?:<h\d[^>]*>(?:(?!</h\d>).)*</h\d>\s*)?<(?:ul|ol)\b.*?</(?:ul|ol)>', o, re.S)
            d[l] = f'<p>{E(T[p][i])}</p>\n<p>{E(T[p][i + 1])}</p>' + ''.join('\n' + x.strip() for x in li) + ''.join('\n<p>' + x.replace('\u200b', '') + '</p>' for x in md)
        PL['cards'][p] = {'before': PL['states'][p], 'desc': d, 'attrs': [], 'del': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
    json.dump(PL, open(f'{PD}/plan_ls.json', 'w'), ensure_ascii=False); print(len(PL['cards']), 'cards in the plan')
