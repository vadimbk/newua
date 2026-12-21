#!/usr/bin/env python3
"""content.py <work dir>: hand-written texts and attributes (s_*.py) + photos_final.json -> content.json for virok_enrich.php, and report.txt with the checks:
numbers no source holds, RU/UK differences, wrong letters, banned words, lengths, repeated texts, old attributes that would be lost."""
import collections, glob, importlib, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import lib
for f in sorted(glob.glob(H + '/s_*.py')): importlib.import_module(os.path.basename(f)[:-3])
F = json.load(open(W + '/facts.json')); D = json.load(open(W + '/before_ls_dump.json')); UK = {}; cnt = collections.Counter()
for l in open(W + '/attr_all.tsv', encoding='utf-8'):
    n, i, r, u = l.rstrip('\n').split('\t'); UK.setdefault(r, u)
NEW = {'Керамическая защита сопла': 'Керамічний захист сопла', 'Работа в любом положении (360°)': 'Робота в будь-якому положенні (360°)', 'Материал сопла': 'Матеріал сопла', 'Клеевой слой': 'Клейовий шар', 'Масса газа, г': 'Маса газу, г', 'Материал дужек': 'Матеріал дужок', 'Материал черенка': 'Матеріал держака'}
ALIAS = {'7789596': '44V140-old'}; NOK = {'1', '2', '3', '5', '10'}
# numbers read from the photos, the NORMA site or converted (kcal/h -> W)
OKN = {'44V151': '330', '1267565050': '9 22 3017 7', '44V160': '3550', '44V166': '1100', '44V169': '1100', '44V179': '1100', '44V148': '37 7500', '44V149': '37 7500', '09V009': '220 240', '09V010': '110'}
num = lambda s: [x.replace(',', '.').rstrip('0').rstrip('.') if re.search(r'[.,]', x) else x for x in re.findall(r'\d+(?:[.,]\d+)?', s)]
BAD = re.compile('(?i)незаменим\\w*|идеальн\\w*|отличн\\w+ выбор\\w*|высочайш\\w*|наилучш\\w*|широк\\w+ спектр\\w*|являє\\w*|повинн?[аоні]\\w*|на протязі|при робот\\w*|наступн\\w+|незамінн\\w*|ідеальн\\w*|найкращ\\w*|гаранти\\w*|гаранті\\w*|наявн\\w*|купит\\w*|скидк\\w*|знижк\\w*|являет\\w*|[\u00ab\u00bb\u201c\u201d\u2013\u2014\u2019]')
O = {}; rep = []; seen = {}; st = collections.Counter()
for p, o in F.items():
    k = ALIAS.get(p, o['code'])
    if k not in lib.C: print('skipped', p, k); continue
    c = lib.C[k]; src = json.dumps([o.get(x) for x in ('code', 'name', 'name_uk', 'old', 'old_uk', 'db', 'ru', 'ua', 'feed')], ensure_ascii=False); base = set(num(src)); N = base | set(OKN.get(k, '').split())
    if k.startswith('44V'): N |= {'50', '7', '16', '360', '521', '417', '45', '190', '200'}
    for n in base:
        for m in (10, 100, 1000, .1, .001):
            v = float(n) * m; N.add(str(int(v)) if v == int(v) else ('%.4f' % v).rstrip('0'))
    at = []; used = set()
    for r, a, b in c['a']:
        u = NEW.get(r) or UK.get(r)
        if not u: rep.append('NO NAME %s %s' % (k, r)); continue
        if r in NEW: cnt[r] += 1
        if r in used: rep.append('TWICE %s %s' % (k, r)); continue
        used.add(r); at.append([r, u, a, b])
        if num(a) != num(b): rep.append('NUM RU/UK %s %s: %s / %s' % (k, r, a, b))
        for v in num(a):
            if v not in N and v not in NOK: rep.append('NUM %s %s: %s' % (k, r, a))
        if re.search('[іїєґІЇЄҐ]', a): rep.append('UK IN RU %s %s: %s' % (k, r, a))
        if re.search('[ыэёъЫЭЁЪ]', b): rep.append('RU IN UK %s %s: %s' % (k, r, b))
        if re.search('[а-яё]{4}', a) and a == b: cnt['same in both: ' + a] += 1
        if re.search('[<>&]', a + b): rep.append('SIGN %s %s' % (k, r))
    old = collections.defaultdict(dict)
    for i, l, n, t in D[p]['attrs']: old[i][str(l)] = (n, t)
    dele = []
    for i, d in old.items():
        if '2' in d and d['2'][0] not in used: rep.append('OLD ATTR %s %s = %s' % (k, d['2'][0], d['2'][1])); dele.append([d['2'][0], d['3'][0]])
    T = c['t']; r, u = T[0] + ' ' + T[1], T[2] + ' ' + T[3]; g = re.sub(r'\d+', '#', r)
    if sorted(num(r)) != sorted(num(u)): rep.append('TEXT NUM RU/UK %s %s / %s' % (k, num(r), num(u)))
    for v in set(num(r)):
        if v not in N and v not in NOK: rep.append('TEXT NUM %s %s' % (k, v))
    if re.search('[іїєґІЇЄҐё]', r): rep.append('LETTERS RU ' + k)
    if re.search('[ыэёъ]', u): rep.append('LETTERS UK %s %s' % (k, re.findall(r'\S*[ыэёъ]\S*', u)))
    if re.search('[A-Za-z][а-яіїє]|[а-яіїє][A-Za-z]', r + u): rep.append('MIXED %s %s' % (k, re.findall(r'\S*(?:[A-Za-z][а-яіїє]|[а-яіїє][A-Za-z])\S*', r + ' ' + u)))
    for w in BAD.findall(r + ' ' + u): rep.append('WORD %s: %s' % (k, w))
    for w in re.findall(r'(?i)\bстан(?:ок|к)\w*', u): rep.append('WORD UK %s: %s' % (k, w))
    if re.search('[<>&]', r + u): rep.append('SIGN TEXT ' + k)
    if o['code'].replace('-1', '') not in r and k not in ('44V140-old', '1267565050', '20V132'): rep.append('NO CODE IN TEXT ' + k)
    if not 330 <= len(r) <= 900: rep.append('LENGTH %s %d' % (k, len(r)))
    if g in seen and seen[g] != k: rep.append('SAME TEXT %s %s' % (k, seen[g]))
    seen[g] = k; st['cards'] += 1; st['attrs'] += len(at); st['chars'] += len(r)
    O[p] = dict(desc={'2': '<p>%s</p>\n<p>%s</p>' % tuple(T[:2]), '3': '<p>%s</p>\n<p>%s</p>' % tuple(T[2:])}, attrs=at, main='', extra=[]); O[p]['del'] = dele
f = W + '/photos_final.json'
if os.path.exists(f):
    for p, u in json.load(open(f)).items():
        if p in O: O[p]['main'], O[p]['extra'] = u['main'], u['extra']
sys.path.append(H + '/../lib'); import kit_purpose; kit_purpose.finish(O, D)   # kit and purpose go to the text, never to the attributes (Vadym 2026-12-21)
json.dump(O, open(W + '/content.json', 'w'), ensure_ascii=False); open(W + '/report.txt', 'w').write('\n'.join(rep) + '\n')
print(dict(st), 'mean text', st['chars'] // st['cards'], 'mean attrs', round(st['attrs'] / st['cards'], 1)); print(dict(cnt)); print(len(rep), 'remarks'); print('\n'.join(rep[:110]))
