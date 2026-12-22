#!/usr/bin/env python3
"""content.py <work dir> <image root>: AI Studio answers (ai/tr_raw_*.txt, ai/keep_tr_raw_*.txt) + photos_use.json -> content.json for
yato_enrich/toya_enrich.php (pid -> {desc: {2, 3}, attrs: [[RU, UK, ru, uk(, 'ext')]], del, main, extra}) and attrs_old.tsv (old rows
kept or dropped). No LLM here: name pairs, units, quotes and dashes are fixed by rule; hand corrections live in fix_attrs.tsv / fix_text.tsv.
Old attribute rows: a row whose name comes again gets the new value; a row whose every number is in one new row is dropped (same fact);
any other old row stays on the card."""
import collections, glob, html, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lib'))
from kit_purpose import _top

W, IMG = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(W + '/dump_ls_first.json')); B = json.load(open(W + '/bundles.json'))
U = json.load(open(W + '/photos_use.json')) if os.path.exists(W + '/photos_use.json') else {}
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip() and not l.startswith('#')] if os.path.exists(f) else []
DICT = {}  # shop attribute names (all groups, any use): RU -> (UK, use count)
for r in rd(W + '/attr_dict_all.tsv'):
    DICT.setdefault(r[1], (r[2], int(r[3])))

R = {}; G = {}
for f in sorted(glob.glob(W + '/ai/groups*.json')): G.update(json.load(open(f)))
for f in sorted(glob.glob(W + '/ai/tr_raw_*.txt')) + sorted(glob.glob(W + '/ai/keep_tr_raw_*.txt')):
    t = open(f).read().strip(); t = re.sub(r'^```\w*\n|\n```\s*$', '', t)
    try: arr = json.loads(t)
    except Exception as e: print('BAD JSON', f, e); continue
    for g in arr: R.setdefault(g['id'], g)
OVER = {r[0]: r[1] for r in rd(HERE + '/group_over.tsv')}  # pid -> gid that replaces its group (7804204 = F245-C2)
TYPO = {'\u00ab': '"', '\u00bb': '"', '\u201c': '"', '\u201d': '"', '\u201e': '"', '\u2019': "'", '\u02bc': "'",
        '\u2014': '-', '\u2013': '-', '\u2026': '...', '\u2212': '-'}


def clean(s):
    s = html.unescape(str(s)).replace('\u00a0', ' ').replace('\u200b', '')
    for a, b in TYPO.items(): s = s.replace(a, b)
    return re.sub(r'[ \t]+', ' ', s).strip()


UNIT = re.compile(r',\s*([^,]{1,12})$')
SHORT = ('В', 'А', 'Вт', 'г', 'кг', 'мм', 'см', 'м', 'Гц', 'мА', '°C', 'с')


def fix_pair(a):
    ru, uk, vr, vu = [clean(x) for x in a[:4]]
    vr = re.sub(r'<\s*', 'менее ', re.sub(r'>\s*', 'более ', vr)); vu = re.sub(r'<\s*', 'менше ', re.sub(r'>\s*', 'більше ', vu))
    if ru in DICT: uk = DICT[ru][0]
    ur, uu = UNIT.search(ru), UNIT.search(uk)
    if ur and not uu: uk = uk + ', ' + ur.group(1)
    elif uu and not ur and uu.group(1) in SHORT: ru = ru + ', ' + uu.group(1)
    u = UNIT.search(ru)
    if u:  # the unit lives in the name: cut it from the end of a plain value
        un = re.escape(u.group(1))
        vr = re.sub(r'\s*' + un + r'$', '', vr); vu = re.sub(r'\s*' + un + r'$', '', vu)
    return [ru, uk, vr, vu]


nums = lambda s: set(re.findall(r'\d+(?:[.,]\d+)?', clean(s).replace(',', '.').replace(' ', '')))
FA = {(r[0], r[1]): r[2:] for r in rd(HERE + '/fix_attrs.tsv')}  # (pid or *, RU name) -> [new RU name or '', ru, uk] or ['DROP']
DEL = {(r[0], r[1]) for r in rd(HERE + '/del_old.tsv')}  # (pid or *, RU name): old row dropped by hand (a fact the maker replaced)
ADD = rd(HERE + '/add_attrs.tsv')  # pid, RU name, UK name, ru, uk: a fact of the old card the answer lost
ASUB = rd(HERE + '/attr_sub.tsv')  # pid or *, RU name, old substring, new substring (RU and UK value)
FT = rd(HERE + '/fix_text.tsv')  # pid or *, lang, old, new


def text(g, lang):
    x = g[{'2': 'ru', '3': 'uk'}[lang]]; h = {'2': ('Функциональные возможности', 'Назначение', 'Комплектация'), '3': ('Функціональні можливості', 'Призначення', 'Комплектація')}[lang]
    intro = clean(x['intro'])
    if not intro.startswith('<p>'): intro = '<p>' + intro + '</p>'
    o = [intro]
    f = [clean(i) for i in x.get('features') or [] if clean(i)]
    if f: o.append('<h2>%s</h2><ul>%s</ul>' % (h[0], ''.join('<li>%s</li>' % i for i in f)))
    fn = FUNC.get(lang) or []
    if fn: o.append('<h2>%s</h2><ul>%s</ul>' % ({'2': 'Дополнительные функции', '3': 'Додаткові функції'}[lang], ''.join('<li>%s</li>' % (i[:1].upper() + i[1:]) for i in fn)))
    if clean(x.get('purpose', '')): o.append('<h2>%s</h2><p>%s</p>' % (h[1], clean(x['purpose'])))
    k = [clean(i) for i in x.get('kit') or [] if clean(i)]
    if k: o.append('<h2>%s</h2><ul>%s</ul>' % (h[2], ''.join('<li>%s</li>' % i for i in k)))
    return '\n'.join(o)


def photo(f):
    h, n = f.split('/'); return 'catalog/product/fnirsi/%s-%s.jpg' % (h, n.split('.')[0])


UKN = {'Глубина обнаружения медного провода от 4 кв. мм, макс.': 'Глибина виявлення мідного дроту від 4 кв. мм, макс.', 'Защита от обратной полярности': 'Захист від зворотної полярності', 'Протоколы быстрой зарядки': 'Протоколи швидкої зарядки', 'Потребление энергии': 'Споживання енергії', 'Поворот экрана': 'Поворот екрана'}
OLDX = json.load(open(HERE + '/old_extra.json')) if os.path.exists(HERE + '/old_extra.json') else {}
CNX = json.load(open(HERE + '/cn_extra.json')) if os.path.exists(HERE + '/cn_extra.json') else {}
O = {}; log = []; miss = []
gid_of = {p: g for g, ps in G.items() for p in ps}
for pid in D:
    g = OVER.get(pid) or gid_of.get(pid)
    if not g or g not in R: miss.append(pid); continue
    r = R[g]; rows = []; seen = set()
    for a in r['attrs']:
        a = fix_pair(a)
        for key in ((pid, a[0]), ('*', a[0])):
            if key in FA:
                fx = FA[key]
                if fx[0] == 'DROP': a = None; break
                a = [fx[0] or a[0], DICT.get(fx[0], (UKN.get(fx[0], a[1]),))[0] if fx[0] else a[1], fx[1] or a[2], fx[2] or a[3]]; break
        if a:
            for sp, sn, so, sw in ASUB:
                if sp in (pid, '*') and sn == a[0]: a[2] = a[2].replace(so, sw); a[3] = a[3].replace(so, sw)
        if not a or not a[2] or not a[3] or a[0].lower() in seen: continue
        if a[2].strip().lower() in ('-', 'нет'): continue  # 'not supported' rows of the maker comparison tables
        seen.add(a[0].lower()); rows.append(a)
    for r_ in ADD:
        if r_[0] == pid and r_[1].lower() not in seen: rows.append(r_[1:5]); seen.add(r_[1].lower())
    old = collections.OrderedDict()
    for aid, lang, nm, tx in D[pid]['attrs']:
        old.setdefault(aid, {})[lang] = (clean(nm), clean(tx))
    dl = []
    for aid, v in old.items():
        if '2' not in v or '3' not in v: continue
        (nr, tr), (nu, tu) = v['2'], v['3']
        if nr.lower() in seen: log.append((pid, 'replaced', nr, tr)); continue
        n0 = nums(tr)
        hit = [a for a in rows if (n0 and n0 <= nums(a[2] + ' ' + a[0])) or (not n0 and a[2].lower() == tr.lower())]
        hit += [a for a in rows if (pid, nr) in DEL or ('*', nr) in DEL][:1]
        if hit: dl.append([nr, nu]); log.append((pid, 'dropped, same fact in ' + hit[0][0], nr, tr))
        else: log.append((pid, 'KEPT', nr, tr))
    FUNC = {'2': [], '3': []}  # functions go to the text, never to the attributes (Vadym 2026-12-22, TOYA)
    for a in [a for a in rows if a[0] in ('Дополнительные функции', 'Особенности')]:
        rows.remove(a); fr, fu = _top(a[2], ';'), _top(a[3], ';')
        if len(fr) == 1: fr, fu = _top(a[2], ','), _top(a[3], ',')
        if len(fr) != len(fu): fr, fu = [a[2]], [a[3]]
        FUNC['2'] += fr; FUNC['3'] += fu
    stem = lambda t: {w[:5] for w in re.findall(r'\w{4,}', t.lower())}
    ft = stem(' '.join(r['ru'].get('features') or []))
    mask = [not stem(i) or len(stem(i) & ft) / len(stem(i)) < .6 for i in FUNC['2']]
    if len(FUNC['3']) == len(mask): FUNC = {'2': [i for i, k in zip(FUNC['2'], mask) if k], '3': [i for i, k in zip(FUNC['3'], mask) if k]}
    desc = {l: text(r, l) for l in ('2', '3')}
    nm = html.unescape(D[pid]['name']['2'])
    if re.search(r'сциллограф|DST-2', nm):  # mains-side checks are not advised for scopes: input limits not checked per model (blog rule)
        for l, w in (('2', 'отключ'), ('3', 'відключ|вимкнен')):
            def cut(m):
                p_ = [x for x in re.split(r'(?<=\.)\s+', m.group(2)) if not (re.search(w, x) and re.search(r'инвертор|генератор|інвертор|низковольтн|низьковольтн', x))]
                return m.group(1) + ' '.join(p_) + m.group(3)
            desc[l] = re.sub(r'(<h2>(?:Назначение|Призначення)</h2><p>)(.*?)(</p>)', cut, desc[l])
    for l, lt, gt in (('2', 'менее ', 'более '), ('3', 'менше ', 'більше ')):  # bare < > in the prose, tags kept
        desc[l] = re.sub(r'<(?![/a-z])\s*', lt, desc[l]); desc[l] = re.sub(r'(?<![a-z0-9"/])>\s*', gt, desc[l])
    if len(G.get(g, [])) > 1:  # shared answer: the intro opens with this card's own name
        for l in ('2', '3'):
            desc[l] = re.sub(r'<strong>.*?</strong>', lambda m_: '<strong>' + html.unescape(D[pid]['name'][l]).replace('&', 'и' if l == '2' else 'і') + '</strong>', desc[l], count=1)
    for p_, l, a, b in FT:
        if p_ in (pid, '*') and l in desc: desc[l] = desc[l].replace(a, b)
    u = U.get(pid, {'main': '', 'extra': []}); extra = []
    main = photo(u['main']) if u['main'] else ''
    if main and D[pid]['image']: extra.append(html.unescape(D[pid]['image']))  # old main goes to the gallery
    extra += [photo(x) for x in u['extra']] + CNX.get(pid, []) + OLDX.get(pid, [])  # fnirsi.cn photos and RCS / duplicate-card photos of old models of models missing on fnirsi.com (looked through by hand)
    O[pid] = {'desc': desc, 'attrs': rows, 'del': dl, 'main': main, 'extra': extra, 'gid': g}
first = {}
for c in O.values():
    for a in c['attrs']:
        if a[0] not in DICT: a[1] = UKN.get(a[0]) or first.setdefault(a[0], a[1])
cnt = collections.Counter(a[0] for c in O.values() for a in c['attrs'])
for c in O.values():  # a new name of fewer than 3 cards -> group "Дополнительные характеристики"
    for a in c['attrs']:
        if a[0] not in DICT and cnt[a[0]] < 3: a.append('ext')
json.dump(O, open(W + '/content.json', 'w'), ensure_ascii=False, indent=1)
open(W + '/attrs_old.tsv', 'w').write('\n'.join('\t'.join(x) for x in log) + '\n')
c = collections.Counter(x[1].split(',')[0] for x in log)
print(len(O), 'cards;', 'no answer:', miss, '; old rows', dict(c), '; ext rows', sum(1 for c in O.values() for a in c['attrs'] if a[-1] == 'ext'))
