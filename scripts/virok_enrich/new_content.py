#!/usr/bin/env python3
"""new_content.py <work dir> check <group> | build
check - the module n_<group>.py against new_facts.json for the codes of that group (groups.json): remarks only.
build - all n_*.py -> cards.json: code -> {name {2,3}, desc {2,3} (HTML, kit and purpose blocks by kit_purpose.finish), attrs [[RU, UK, ru, uk]]}
        and report.txt. Checks: numbers no source holds, RU/UK differences, wrong letters, banned words, lengths, unknown attribute names,
        code in name and text, repeated texts."""
import collections, glob, html, importlib, json, os, re, sys
W, CMD = sys.argv[1:3]; G = sys.argv[3] if len(sys.argv) > 3 else None; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import newlib
F = json.load(open(W + '/new_facts.json')); GR = json.load(open(W + '/groups.json'))
mods = [H + '/n_%s.py' % G] if CMD == 'check' else sorted(glob.glob(H + '/n_*.py'))
for f in mods: importlib.import_module(os.path.basename(f)[:-3])
UK = {}
for l in open(W + '/attr_all.tsv', encoding='utf-8'):
    r, u = l.rstrip('\n').split('\t')[:2]; UK.setdefault(r, u)
UK.update(newlib.NEWNAME); NOK = {'1', '2', '3', '4', '5', '10', '100'}
num = lambda s: [x.replace(',', '.').rstrip('0').rstrip('.') if re.search(r'[.,]', x) else x for x in re.findall(r'\d+(?:[.,]\d+)?', s)]
BAD = re.compile('(?i)незаменим\\w*|идеальн\\w*|отличн\\w+ выбор\\w*|высочайш\\w*|наилучш\\w*|широк\\w+ спектр\\w*|являє\\w*|являт\\w*|повинн?[аоіеи]?\\b|на протязі|при робот\\w*|наступн\\w+|незамінн\\w*|ідеальн\\w*|найкращ\\w*|гаранти\\w*|гаранті\\w*|наявн\\w*|наличи\\w*|купит\\w*|купуй\\w*|скидк\\w*|знижк\\w*|являет\\w*|в нашем магазин\\w*|в описании|в описі|не указан\\w*|не вказан\\w*|[\u00ab\u00bb\u201c\u201d\u201e\u2013\u2014\u2019\u2026]')
codes = [k for k, g in GR.items() if CMD == 'build' or g == G]; rep = []; st = collections.Counter(); seen = {}; O = {}
for k in codes:
    if k not in newlib.C: rep.append('MISSING ' + k); continue
    o = F[k]; c = newlib.C[k]
    src = ' '.join([k, o['feed']['name'], o['feed']['text']] + [o.get(l, {}).get(x, '') for l in ('ru', 'ua') for x in ('name', 'text')])
    base = set(num(src)); N = set(base)
    for n in base:
        for m in (10, 100, 1000, .1, .01, .001):
            v = float(n) * m; N.add(str(int(v)) if v == int(v) else ('%.4f' % v).rstrip('0'))
    nr, nu = c['n']
    if not nr.endswith(k) or not nu.endswith(k): rep.append('NAME NO CODE AT END %s' % k)
    if len(nr) > 130 or len(nu) > 130: rep.append('NAME LONG %s %d' % (k, max(len(nr), len(nu))))
    if re.search(r'Ø=|\b[LlbhH]\s*=|\bTM\b|ТМ|\[', nr + nu): rep.append('NAME LEFTOVER %s' % k)
    if sorted(num(nr)) != sorted(num(nu)): rep.append('NAME NUM RU/UK %s' % k)
    for v in num(nr):
        if v not in N and v not in NOK: rep.append('NAME NUM %s %s' % (k, v))
    if re.search('[іїєґІЇЄҐ]', nr): rep.append('NAME UK LETTERS IN RU ' + k)
    if re.search('[ыэёъЫЭЁЪ]', nu): rep.append('NAME RU LETTERS IN UK ' + k)
    at = []; used = set()
    for r, a, b in c['a']:
        u = UK.get(r)
        if not u: rep.append('NO NAME %s %s' % (k, r)); continue
        if r in used: rep.append('TWICE %s %s' % (k, r)); continue
        used.add(r); at.append([r, u, a, b]); st['attrs'] += 1
        if r in ('Назначение', 'Комплектация'): continue
        if num(a) != num(b): rep.append('NUM RU/UK %s %s: %s / %s' % (k, r, a, b))
        for v in num(a):
            if v not in N and v not in NOK: rep.append('NUM %s %s: %s' % (k, r, a))
        if re.search('[іїєґІЇЄҐ]', a): rep.append('UK IN RU %s %s: %s' % (k, r, a))
        if re.search('[ыэёъЫЭЁЪ]', b): rep.append('RU IN UK %s %s: %s' % (k, r, b))
        if re.search('[<>&]', a + b): rep.append('SIGN %s %s' % (k, r))
        if re.search(r',\s*[a-zа-я.]+$', r) and not re.fullmatch(r'[\d.,\- x]+', a.strip()): rep.append('UNIT NAME, NOT A NUMBER %s %s: %s' % (k, r, a))
    if 'Назначение' not in used: rep.append('NO PURPOSE ' + k)
    T = c['t']; r, u = T[0] + ' ' + T[1], T[2] + ' ' + T[3]; g = re.sub(r'\d+', '#', r)
    if sorted(num(r)) != sorted(num(u)): rep.append('TEXT NUM RU/UK %s %s / %s' % (k, num(r), num(u)))
    for v in set(num(r)):
        if v not in N and v not in NOK: rep.append('TEXT NUM %s %s' % (k, v))
    if re.search('[іїєґІЇЄҐ]', r): rep.append('LETTERS RU ' + k)
    if re.search('[ыэёъ]', u): rep.append('LETTERS UK %s %s' % (k, re.findall(r'\S*[ыэёъ]\S*', u)))
    if re.search('[A-Za-z][а-яіїє]|[а-яіїє][A-Za-z]', r + u + nr + nu): rep.append('MIXED %s %s' % (k, re.findall(r'\S*(?:[A-Za-z][а-яіїє]|[а-яіїє][A-Za-z])\S*', r + ' ' + u + ' ' + nr + ' ' + nu)))
    for w in BAD.findall(r + ' ' + u + ' ' + nr + ' ' + nu + ' ' + json.dumps(c['a'], ensure_ascii=False)): rep.append('WORD %s: %s' % (k, w))
    for w in re.findall(r'(?i)\bстан(?:ок|к)\w*', u): rep.append('WORD UK %s: %s' % (k, w))
    if re.search('[<>&]', r + u + nr + nu): rep.append('SIGN TEXT ' + k)
    if k not in T[0] or k not in T[2]: rep.append('NO CODE IN FIRST PARAGRAPH ' + k)
    if not 330 <= len(r) <= 900: rep.append('LENGTH RU %s %d' % (k, len(r)))
    if not 280 <= len(u) <= 950: rep.append('LENGTH UK %s %d' % (k, len(u)))
    if g in seen: st['same text as another card (digits aside)'] += 1
    seen[g] = k; st['cards'] += 1; st['chars'] += len(r)
    O[k] = dict(name={'2': nr, '3': nu}, desc={'2': '<p>%s</p>\n<p>%s</p>' % tuple(T[:2]), '3': '<p>%s</p>\n<p>%s</p>' % tuple(T[2:])}, attrs=at)
print(dict(st), 'mean RU text', st['chars'] // max(st['cards'], 1)); print(len(rep), 'remarks'); print('\n'.join(rep[:200]))
if CMD == 'build':
    sys.path.append(H + '/../lib'); import kit_purpose
    D = {k: {'name': {'2': html.escape(o['name']['2']), '3': html.escape(o['name']['3'])}, 'desc': {'2': '', '3': ''}} for k, o in O.items()}
    kit_purpose.finish(O, D)
    json.dump(O, open(W + '/cards.json', 'w'), ensure_ascii=False, indent=0); open(W + '/report.txt', 'w').write('\n'.join(rep) + '\n')
