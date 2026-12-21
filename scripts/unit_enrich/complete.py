#!/usr/bin/env python3
"""complete.py <dir> <pass dir> <db>: every parameter of the maker (norm.json) goes to its own attribute of the card; what the attributes hold
is then removed from the description. Input <pass dir>: cards_<db>.json, all_attrs_<db>.tsv, plan_<db>.json (empty plan with the states).
Output: the plan for unit_enrich.php apply, conflicts.tsv (present value against the maker's), left.tsv (spec lines still in the texts)."""
import collections, html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from units import conv, left, fahr
from strict import load, nums, near, stems
D, PD, DB = sys.argv[1:4]; TM, _ = load(D); N = json.load(open(f'{D}/norm.json')); A = json.load(open(f'{PD}/cards_{DB}.json')); P = json.load(open(f'{PD}/plan_{DB}.json')); P['cards'] = {}; P['new_attrs'] = P['new_attrs'] or {}
key = lambda s: re.sub(r"[\s,.:;'\"`()/\-]+", '', s.lower()).replace('\u0451', '\u0435'); cap = lambda s: s[:1].upper() + s[1:]
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace('\xa0', ' ')).strip()
ALL = collections.defaultdict(list); BY = {}
for l in open(f'{PD}/all_attrs_{DB}.tsv'):
    c = l.rstrip('\n').split('\t'); ALL[key(c[1])].append((int(c[3]), int(c[0]), c[1], c[2])); BY[int(c[0])] = (c[1], c[2])
OV = {}
for l in open(f'{HERE}/overrides2.tsv') if os.path.exists(f'{HERE}/overrides2.tsv') else []:
    c = l.rstrip('\n').split('\t')
    if len(c) >= 3: OV[(c[0], c[1])] = c[2]
NAMED = {'постоянноенапряжение': 'Постоянное напряжение (DC)', 'переменноенапряжение': 'Переменное напряжение (AC)', 'постоянныйток': 'Постоянный ток (DC)', 'переменныйток': 'Переменный ток (AC)', 'постоянное+переменноенапряжение': 'Переменное + постоянное напряжение (AC+DC)'}; O0 = json.load(open(f'{D}/cards_{DB}_0.json')); RNG = {}
DUP = [l.rstrip('\n').split('\t') for l in open(f'{HERE}/dup_pairs2.tsv') if l[0] != '#']
MAN = collections.defaultdict(list)
for l in open(f'{HERE}/manual_attrs.tsv'):
    q = l.rstrip('\n').split('\t')
    if len(q) == 4: MAN[q[0]].append(q[1:])
MTX = {}
for l in open(f'{HERE}/manual_texts.tsv'):
    q = l.rstrip('\n').split('\t'); MTX[q[0]] = {'2': q[1], '3': q[2]}
GONE = {}; DIFF = []; UNEQ = []; TAB = []; src = open(f'{HERE}/move_rest.py').read(); exec(src[src.index('CANON = ['):src.index('QTY = re')])
cnt = collections.Counter(); miss = collections.Counter(); CONF = []; LEFT = []
def t1(k, s, i):
    if (k, s) in TM: return TM[(k, s)][i]
    if k == 'v' and ('v', 'accuracy ' + s) in TM: return re.sub(r'^(\u043f\u043e\u0433\u0440\u0435\u0448\u043d\u043e\u0441\u0442\u044c|\u043f\u043e\u0445\u0438\u0431\u043a\u0430) ', '', TM[(k, 'accuracy ' + s)][i])
    if not left(s): return conv(s, 'uk' if i else 'ru')
    if k == 'p' and ('p', cap(s)) in TM: return TM[('p', cap(s))][i]
    miss[(k, s)] += 1; return None
U = r'(?:[\u043c\u043a\u041c\u0413\u0433\u043d\u043f\u0422]?(?:\u0412|\u0410|\u041e\u043c|\u0424|\u0413\u0446|\u0413\u043d|\u043c|\u0412\u0442)|\u00b0C|\u043c\u043a[\u0412\u0410\u0424]|\u043e\u0431/\u043c[\u0438\u0456]\u043d|\u043b\u043a|%|\u0441|\u043b[\u044e\u0443]\u043a\u0441|\u043c/\u0441)'
def tidy_v(t, i):
    t = re.sub(r'\s+', ' ', fahr(t)).strip(' ;,.'); t = re.sub(r'\s*(~|(?<=[\w%]) - (?=\d))\s*', lambda m: m.group(1).strip(), t)
    t = re.sub(r'(?<![\d,])(-?\d[\d,]*) (' + U + r')([~-])(-?\d[\d,]*) \2(?![\w/])', r'\1\3\4 \2', t)  # 0,1 Ohm-0,9 Ohm -> 0,1-0,9 Ohm
    t = re.sub(r'(?<=\d)[xX\u0445](?=\d)', ' \u00d7 ', t).replace('\u221a', '+').replace('\u2714', '+')
    t = re.sub(r'(?<=[A-Za-z\d])(\u0431\u043e\u043b\u0435\u0435|\u043c\u0435\u043d\u0435\u0435|\u043f\u043e\u043d\u0430\u0434|\u043c\u0435\u043d\u0448\u0435) ', r' \1 ', t)
    t = re.sub(r'(?<=\d)ppm', ' ppm', t); t = re.sub(r'(\d) ?\u00d7 ?10-5 ?D', lambda m: m.group(1) + '\u00d710^(-5)\u00d7D', t)
    t = t.replace('<=', '\u2264').replace('>=', '\u2265')
    return t.replace('<', '\u043c\u0435\u043d\u0448\u0435 ' if i else '\u043c\u0435\u043d\u0435\u0435 ').replace('>', '\u043f\u043e\u043d\u0430\u0434 ' if i else '\u0431\u043e\u043b\u0435\u0435 ')
def value(parts, i):
    """[[label, value, accuracy]] -> 'label: v +-a, v +-a; label: ...' or None when something is not translated"""
    o = collections.OrderedDict(); many = len(parts) > 1
    for lab, v, a in parts:
        l = t1('p', lab, i) if lab else ''; x = t1('v', v, i) if v else ''; y = t1('v', a, i) if a else ''
        if l is None or x is None or y is None: return None
        x = tidy_v(x, i); y = tidy_v(y, i); w = (x + (' ' if many or lab else '; ') + y) if x and y else x or y
        q = o.setdefault(l, [])
        if w and w not in q: q.append(w)
    return '; '.join((f'{cap(l)}: ' if l else '') + (', ' if l else '; ').join(w) for l, w in o.items() if w)
W = {}; USE = collections.Counter()
for p, L in N.items():  # step 1: names and values
    W[p] = E = []
    for e in L:
        t = e['t']
        if t[0] == 'skip': continue
        if t[0] == 'ids': ids = [int(x) for x in t[1].split(',')]; r, u = BY[ids[0]]; mode = t[2]
        elif t[0] == 'new': ids = [z[1] for z in sorted(ALL.get(key(t[1]), []), reverse=True)]; r, u = (BY[ids[0]] if ids else t[1:3]); mode = 'value'
        else:
            ex = [('p', e['name']), ('p', cap(t[1])), ('p', t[1])]; z = next((TM[k] for k in ex if k in TM), None)
            if not z: miss[('p', e['name'])] += 1; continue
            r, u = (re.sub(r'\s*\((?:\u0412|\u0410|\u041e\u043c|\u0424|\u0413\u0446|\u0413\u043d|\u0447|\u043c\u0438\u043d|\u0445\u0432|\u0433|\u043c\u043c|\u043d\u043c)\)$', '', cap(x)) for x in z); ids = [z[1] for z in sorted(ALL.get(key(r), []), reverse=True)]; mode = 'free'
            if ids: r, u = BY[ids[0]]
        v = [value(e['parts'], 0), value(e['parts'], 1)] if e['parts'] else ['+', '+']
        if None in v or not v[0] or not v[1]:
            if None in v: cnt['value not translated'] += 1; continue
            v = ['+', '+']
        E.append(dict(ids=ids, r=r, u=u, v=v, mode=mode, plus=not e['parts'], name=e['name'], raw=e['parts'])); USE[key(r)] += 1
SAME = {'Сопротивление изоляции': ['Измерение сопротивления изоляции'], 'Ток нагрузки': ['Номинальный ток'], 'Сопротивление заземления': ['Измерение сопротивления заземления'], 'Пусковой ток (INRUSH)': ['Пусковой ток'], 'Переменное + постоянное напряжение (AC+DC)': ['Постоянное + переменное напряжение'],
        'Частота измерений': ['Частота дискретизации', 'Частота выборки', 'Время выборки'], 'Диапазон измерения температуры': ['Температура', 'Диапазон температур', 'Диапазон измерений температуры'], 'Диапазон измерения влажности': ['Относительная влажность', 'Диапазон влажности'], 'Категория безопасности': ['Категория перенапряжения'], 'Хранение данных': ['Запись данных', 'Память'],
        'Экран': ['Дисплей', 'Размер дисплея'], 'Дисплей': ['Экран'], 'Диапазон измерения': ['Диапазон измерений', 'Диапазон измерения, м', 'Диапазон'], 'Погрешность измерения': ['Точность измерения', 'Погрешность'], 'Условия эксплуатации': ['Рабочая среда'], 'Источник питания': ['Питание'], 'Время работы от батареи': ['Время работы'], 'Длина зонда': ['Длина шланга, м', 'Длина, м'], 'Диаметр объектива': ['Диаметр линзы'], 'Проверка чередования фаз': ['Чередование фаз']}
XN = ('\u0414\u043e\u043f\u043e\u043b\u043d\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0435 \u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0438', 664); FN = 1737
YES = {'+', '\u0435\u0441\u0442\u044c', '\u0434\u0430', '\u0454', '\u0442\u0430\u043a', '\u0432\u0431\u0443\u0434\u043e\u0432\u0430\u043d\u0430', '\u2714'}
NO = re.compile(r'^(\u043d\u0435\u0442|\u043d\u0435\u043c\u0430\u0454|\u043d\u0435 |-|\u0431\u0435\u0437)', re.I)
def allin(a, b): return bool(a) and all(near(x, b) for x in a)
def lx(raw):
    r = html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', raw))); m = re.match(r'^\s*([^:\u00a0]{2,70}?)[ \t]*\u00a0[\u00a0 \t]+(?=\S)', r)
    return un(raw) if not m else re.sub(r'\s+', ' ', m.group(1).strip() + ': ' + r[m.end():].replace('\u00a0', ' ')).strip()
VAL = r'(?:(?:[<>\u2264\u2265\u00b1~+\-=]|\u0434\u043e |\u043e\u0442 |\u0432\u0456\u0434 |\u043e\u043a\u043e\u043b\u043e |\u0431\u043b\u0438\u0437\u044c\u043a\u043e )+ ?)?\d.*'
def pair(x, raw, sp, h=''):
    """a spec line -> (name, value) or None"""
    x = x.strip(' ;.*-'); nb = bool(re.search(r'\u00a0[\u00a0 \t]+\S', html.unescape(html.unescape(raw)))) and ':' in x; tick = r'(?:\u221a|\u2714|\+|\u0435\u0441\u0442\u044c|\u0454|\u0434\u0430|\u0442\u0430\u043a)'
    m = re.match(r'^([^:]{2,80}?)\s*:?\s+(' + tick + r')$', x, re.I) or re.match(r'^([^:]{2,80}?)\s*:\s*(' + tick + r')$', x, re.I)
    if m: return cap(m.group(1).strip(' *-')), '+'
    m = re.match(r'^((?:\u0412\u0435\u0441|\u0412\u0430\u0433\u0430|\u041c\u0430\u0441\u0441?\u0430|\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u0438?\u044b?)[^\d:]{0,30}?):?\s+(' + VAL + ')$', x, re.I)
    if m: return cap(m.group(1).strip()), m.group(2)
    m = re.match(r'^([^:]{2,70}?)\s*:\s*(.+)$', x)
    if m and not nb and (len(m.group(2)) > 110 and len(nums(m.group(2))) < 4 or re.search(r'\d.*,', m.group(1))): return None
    if m and len(m.group(2)) <= 420 and not m.group(2).endswith(':'):
        if nb or sp or not STAY.search(m.group(1).lower()) and len(m.group(2)) <= 60 and re.search(r'\d|[A-Z]{2}', m.group(2)) and not re.search('[.!?] ', m.group(2)): return cap(m.group(1).strip(' *-')), m.group(2)
        return None
    m = re.match(r'^([^\d:<>\u2264\u2265\u00b1~+\-]{4,60}?),? (' + VAL + ')$', x) if sp else None
    if m: return cap(m.group(1).strip()), m.group(2)
    if re.match(r'^[<>\u2264\u00b1~]?\s*\d[\d.,]*\s?(?:\u2126|\u03a9|[\u0400-\u042f\u0430-\u044fA-Za-z\u2103\u00b0%\u03bc]{1,4})\b', x) and re.search(r'\u00b1|~|/', x) and 3 < len(h) < 70 and not SPECH.search(h) and not KITH.search(h): return cap(h.rstrip(': ')), x
    return None
def li_split(t): return list(re.finditer(r'<li[^>]*>((?:(?!<li\b|</li>).)*)</li>\s*', t, flags=re.S | re.I))
SPECH = re.compile(r'\u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442|\u043f\u0430\u0440\u0430\u043c\u0435\u0442\u0440|\u0441\u043f\u0435\u0446\u0438\u0444[\u0438\u0456]\u043a\u0430\u0446', re.I); KITH = re.compile(r'\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442|\u043f\u043e\u0441\u0442\u0430\u0432', re.I)
def heading(t, i):
    """the last heading above position i, also a plain line right above the list"""
    u = [m.start() for m in re.finditer(r'<(?:ul|ol)\b', t[:i], re.I)]
    if u and '</ul' not in t[u[-1]:i].lower():
        q = [un(x) for x in re.split(r'<br\s*/?>|</?(?:p|h\d|div|ul|ol|li)\b[^>]*>', t[:u[-1]], flags=re.I)]; q = [x for x in q if x]
        if q and len(q[-1]) < 120: return q[-1]
    h = list(re.finditer(r'<(h\d|strong|b|p)\b[^>]*>((?:(?!<li\b|</\1>).){2,120})</\1>', t[:i], flags=re.S | re.I)); return un(h[-1].group(2)) if h else ''
def br_lines(t):
    """lines between <br> outside of lists: spans (start, end) of the short ones"""
    o = []; pos = 0; depth = 0
    for m in re.finditer(r'<br\s*/?>\s*|</?(?:p|h\d|div|ul|ol|table|tr|td)\b[^>]*>|$', t, re.I):
        if depth == 0 and (m.group(0).lower().startswith('<br') or o and o[-1][1] == pos):
            if 2 < len(un(t[pos:m.start()])) < 170: o.append((pos, m.end() if m.group(0).lower().startswith('<br') else m.start()))
        if re.match(r'<(ul|ol|table)', m.group(0), re.I): depth += 1
        elif re.match(r'</(ul|ol|table)', m.group(0), re.I): depth -= 1
        pos = m.end()
    return o
def said(x, at, j, spec=False):
    """is the line held by one of the attributes (j = 0 ru, 1 uk)"""
    q = [z for z in nums(x) if z]; s = stems(x); lab = x.split(':')[0] if ':' in x else x
    for n, (r, u, *_) in at.items():
        v = (r, u)[j]; nn = NM[n][j]
        if n in (XN[0],): 
            if q and len(q) > 0 and allin(q, nums(v)) and stems(lab) and stems(lab) <= stems(v): return n
            continue
        if q:
            if len(q) >= 2 and spec and len(x) < 160 and allin(q, nums(v)) and len(nums(v)) <= len(q) + 2: return n
            if allin(q, nums(v + ' ' + nn)) and (stems(lab) & stems(nn) or len(q) >= 3 or stems(lab) and stems(lab) <= stems(v)): return n
        elif s and len(x) < 90 and not NO.match(v):
            if s <= stems(nn) or len(s) >= 1 and stems(lab) and s <= stems(nn + ' ' + v) and len(x) < 60: return n
    return None
for p, c in A.items():
    at = {}; NM = {}; new = {'before': P['states'][p], 'desc': {}, 'attrs': [], 'del': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
    for i, v in (c['a'] or {}).items():
        if '2' in v and '3' in v: at[v['2'][0]] = [v['2'][1], v['3'][1], int(i)]; NM[v['2'][0]] = (v['2'][0], v['3'][0])
    orig = {k: list(v) for k, v in at.items()}; ch = {}
    desc = {l: html.unescape(c['d'][l]['description']) if '&lt;' in c['d'][l]['description'][:400] else c['d'][l]['description'] for l in '23'}; txt = un(desc['2'])
    def put(r, u, aid, v1, v2): at[r] = [v1, v2, aid]; NM[r] = (r, u); ch[r] = 1
    extra = []; fun = []
    for e in W.get(p, []):
        have = next((n for n, z in at.items() if z[2] in e['ids']), None) or next((n for n in at if key(n) == key(e['r'])), None) or next((n for n in SAME.get(e['r'], []) if n in at), None); v1, v2 = e['v']; m = [x for x in nums(v1) if x]
        if e['mode'] == 'kit':
            if not have: put(e['r'], e['u'], e['ids'][0], v1, v2); cnt['kit added'] += 1
            continue
        if e['plus']:
            if have: continue
            if e['mode'] == 'free' and not e['ids'] or e['mode'] == 'free' and USE[key(e['r'])] < 3:
                s = stems(e['r'])
                if s and (s <= stems(txt) or any(s <= stems(n + ' ' + z[0]) for n, z in at.items())): continue
                fun.append((e['r'], e['u'])); continue
            put(e['r'], e['u'], e['ids'][0] if e['ids'] else 0, '+', '+'); cnt['function added'] += 1; continue
        if not have:
            if e['mode'] in ('size', 'weight') : 
                if e['mode'] == 'weight':
                    g = re.fullmatch(r'\D*?([\d,]+) (\u043a?\u0433)\b.*', v1)
                    if not g or ';' in v1: put('\u0412\u0435\u0441 \u043d\u0435\u0442\u0442\u043e', '\u0412\u0430\u0433\u0430 \u043d\u0435\u0442\u0442\u043e', 2376, v1, v2); continue
                    w = float(g.group(1).replace(',', '.')) * (1000 if g.group(2) != '\u0433' else 1); v1 = v2 = f'{w:g}'.replace('.', ',')
            q = [x for x in m]
            w = next((n for n, z in at.items() if q and allin(q, nums(z[0])) and (stems(n) & stems(e['r']) or n == XN[0] and stems(e['r']) <= stems(z[0])) and n != XN[0]), None)
            if w: cnt['said by a similar attribute'] += 1; continue
            if e['mode'] == 'free' and (USE[key(e['r'])] < 3 and not e['ids'] or len(e['r']) > 70): extra.append((e['r'], e['u'], v1, v2)); continue
            if e['r'].endswith(', \u043c\u043c'): v1, v2 = re.sub(' \u043c\u043c$', '', v1), re.sub(' \u043c\u043c$', '', v2)
            put(e['r'], e['u'], e['ids'][0] if e['ids'] else 0, v1, v2); cnt['value added'] += 1; continue
        t = at[have]; o = [x for x in nums(t[0]) if x]; low = t[0].strip().lower(); d = OV.get((p, have), '')
        if d == 'keep' or e['mode'] in ('size', 'weight', 'mm', 'watt', 'nm') and d != 'maker': continue
        if m and allin(m, o) and d != 'maker': continue
        if not m and low not in YES and d != 'maker': continue
        if d != 'maker' and not (low in YES or not o and not NO.match(low) and len(low) < 25 or o and allin(o, m)):
            CONF.append((p, c['d']['2']['name'], have, t[0], v1, e['mode'])); continue
        if have.endswith(', \u043c\u043c'): v1, v2 = re.sub(' \u043c\u043c$', '', v1), re.sub(' \u043c\u043c$', '', v2)
        if d != 'maker' and not o and low not in YES and key(low) not in key(v1): v1, v2 = f'{t[0].strip()}; {v1}', f'{t[1].strip()}; {v2}'
        if t[0] != v1: put(have, NM[have][1], t[2], v1, v2); cnt['made complete'] += 1
    for l0, j in (('2', 0),):
        G = []
        for l in '23':
            g = collections.OrderedDict(); cur = None; o0 = O0[p]['d'][l]['description']; o0 = html.unescape(o0)
            for m in li_split(o0):
                x = lx(m.group(1)).strip()
                if re.match(r'^[^:\d]{3,60}:$', x): cur = cap(x[:-1].strip()); continue
                if cur and re.match(r'^(?:\u0434\u043e |\u043e\u0442 |[<>~\u2264-])?\s*\d', x) and len(x) < 120: g.setdefault(cur, []).append(re.sub(r'\u00b1 (?=\()', '\u00b1', re.sub(r'(?<=\d)\.(?=\d)', ',', x.strip(' ;.')))); continue
                cur = None
            G.append([(k, v) for k, v in g.items()])
        if G[0] and len(G[0]) == len(G[1]) and any(re.match(r'^\s*[\d<~]', lx(m.group(1))) for m in li_split(desc['2'])):
            for (n1, v1), (n2, v2) in zip(*G):
                z = next((z for rx, z in CANON if re.search(rx, n1.lower())), 0); q = NAMED.get(key(n1)); r = q or (BY[z][0] if isinstance(z, int) and z else z[0] if z else n1); a1, a2 = '; '.join(v1), '; '.join(v2); h = max(ALL.get(key(r), [(0, 0, '', '')])); have = next((n for n in at if key(n) == key(r)), None)
                if KITH.search(n1): continue
                if have and len(v1) > at[have][0].count('\u00b1') and re.search(r'\u00b1', a1): put(have, NM[have][1], at[have][2], a1, a2); cnt['ranges restored'] += 1
                elif not have and h[1]: put(h[2], h[3], h[1], a1, a2); cnt['ranges restored'] += 1
                elif not have: extra.append((n1, n2, a1, a2)); cnt['ranges restored'] += 1
                RNG.setdefault(p, set()).update(re.sub(r'\W', '', x.replace(',', '').replace('.', '')) for x in v1 + v2)
    for a0, b0 in DUP:
        if a0 in at and b0 in at and nums(at[a0][0]) and set(nums(at[a0][0])) == set(nums(at[b0][0])):
            if a0 in orig: new['del'].append({'aid': at[a0][2], 'name': a0})
            del at[a0]; ch.pop(a0, None); cnt['same value twice, one dropped'] += 1
    # the common attribute: items that have a home now leave it, the rare ones of the maker join it
    if XN[0] in at:
        z = [re.split(r'; (?=[A-Z\u0410-\u042f\u0401\u0406\u0407\u0404][^:;]{2,70}: )', x) for x in at[XN[0]][:2]]
        if len(z[0]) == len(z[1]):
            keep = []; rest = {n: v for n, v in at.items() if n != XN[0]}
            for a, b in zip(*z):
                n, _, v = a.partition(': '); n2, _, v2 = b.partition(': ')
                if v and said(a, rest, 0): cnt['common attribute: item has a home'] += 1; continue
                k = key(n); h = max(ALL.get(k, [(0, 0, '', '')]))
                if v and h[0] >= 3 and h[2] not in at: put(h[2], h[3], h[1], v, v2); cnt['common attribute: item moved out'] += 1; continue
                keep.append((a, b))
            for r, u, v1, v2 in extra:
                if not any(key(r) == key(a.split(':')[0]) for a, _ in keep): keep.append((f'{r}: {v1}', f'{u}: {v2}')); cnt['rare value'] += 1
            v = '; '.join(a for a, _ in keep), '; '.join(b for _, b in keep)
            if not keep: del at[XN[0]]; new['del'].append({'aid': XN[1], 'name': XN[0]})
            elif v[0] != at[XN[0]][0]: put(XN[0], BY[XN[1]][1], XN[1], *v)
        elif extra: put(XN[0], BY[XN[1]][1], XN[1], at[XN[0]][0] + '; ' + '; '.join(f'{r}: {v}' for r, _, v, _ in extra), at[XN[0]][1] + '; ' + '; '.join(f'{u}: {v}' for _, u, _, v in extra))
    elif extra: put(XN[0], BY[XN[1]][1], XN[1], '; '.join(f'{r}: {v}' for r, _, v, _ in extra), '; '.join(f'{u}: {v}' for _, u, _, v in extra)); cnt['rare value'] += len(extra)
    if fun:
        f1, f2 = (', '.join(dict.fromkeys(x[i] if i2 == 0 or re.match(r'[A-Z\u0400-\u042f]{2}|[A-Z]', x[i]) else x[i][:1].lower() + x[i][1:] for i2, x in enumerate(fun))) for i in (0, 1)); n = BY[FN][0]
        put(n, BY[FN][1], FN, (at[n][0] + ', ' if n in at else '') + f1, (at[n][1] + ', ' if n in at else '') + f2); cnt['more functions'] += len(fun)
    for n0, z in list(at.items()):
        q = [re.sub(r'\s*\((?:\u0443\u0441\u0442\u0430\u0440\u0435\u0432\u0448|\u0437\u0430\u0441\u0442\u0430\u0440\u0456\u043b)[^)]*\)|\bN/A (?=\u00b1)|: \u041d/\u0414(?=:)', '', x) for x in z[:2]]
        if re.match(r'^/ (\u0423\u0441\u0442\u0430\u0440|\u0417\u0430\u0441\u0442)', q[0]):
            if n0 in orig: new['del'].append({'aid': z[2], 'name': n0})
            del at[n0]; ch.pop(n0, None); continue
        if q != z[:2]: z[0], z[1] = q; ch[n0] = 1
        w = re.search(r', (\u0433|\u043a\u0433|\u043c\u043c|\u043c|\u0412\u0442|\u0412|\u0410)$', n0)
        if w and re.fullmatch(r'[\d.,]+ ' + w.group(1), z[0]) and z[0] == z[1]: z[0] = z[1] = z[0].split(' ')[0]; ch[n0] = 1
    for n0, z in at.items():  # comparison signs of the old values
        if re.search('[<>]', z[0] + z[1]):
            q = [re.sub(r'\s+', ' ', x.replace('<=', '\u2264').replace('>=', '\u2265').replace('\u2264\u2264', '\u2264').replace('<', a).replace('>', b)).strip() for x, a, b in ((z[0], ' \u043c\u0435\u043d\u0435\u0435 ', ' \u0431\u043e\u043b\u0435\u0435 '), (z[1], ' \u043c\u0435\u043d\u0448\u0435 ', ' \u043f\u043e\u043d\u0430\u0434 '))]
            z[0], z[1] = q; ch[n0] = 1
    for n0, r0, u0 in MAN.get(p, []):
        if r0 == '': 
            if n0 in at:
                if n0 in orig: new['del'].append({'aid': at[n0][2], 'name': n0})
                del at[n0]; ch.pop(n0, None)
        else: h = max(ALL[key(n0)]); put(n0, NM[n0][1] if n0 in at else h[3], at[n0][2] if n0 in at else h[1], r0, u0)
    # the description: kit -> attribute, lines the attributes hold -> out
    K = {l: [m for m in li_split(desc[l]) if KITH.search(heading(desc[l], m.start())) and not SPECH.search(heading(desc[l], m.start()))] for l in '23'}
    kn = next((n for n, z in at.items() if z[2] in (3824, 2056, 3627)), None)
    if K['2'] and K['3'] and len(K['2']) == len(K['3']):
        kv = [', '.join((lambda s: s if i == 0 or re.match(r'[A-Z]|[\u0400-\u042f]{2}', s) else s[:1].lower() + s[1:])(re.sub(r'<', '', un(m.group(1)).replace('\u2014', '-').replace('\u2013', '-').strip(' ;.,'))) for i, m in enumerate(K[l])) for l in '23']
        if not kn or len(kv[0]) > len(at[kn][0]) * .8: put(kn or BY[3824][0], NM[kn][1] if kn else BY[3824][1], at[kn][2] if kn else 3824, *kv); cnt['kit taken from the text'] += 1
        kn = kn or BY[3824][0]
    LI = {l: li_split(desc[l]) for l in '23'}; same = len(LI['2']) == len(LI['3'])
    def held(i, l, j, sp):
        if not same: return said(lx(LI[l][i].group(1)), at, j, sp)
        return said(lx(LI['2'][i].group(1)), at, 0, sp) or said(lx(LI['3'][i].group(1)), at, 1, sp)
    def spec_left(l, j):
        o = []; kits = {m.start() for m in K[l]} if kn and len(K['2']) == len(K['3']) else set()
        for i, m in enumerate(LI[l]):
            x = lx(m.group(1)); h = heading(desc[l], m.start()); sp = bool(SPECH.search(h) or same and SPECH.search(heading(desc['2'], LI['2'][i].start())))
            if m.start() in kits or not x or held(i, l, j, sp) or re.sub(r'\W', '', x.replace(',', '').replace('.', '')) in RNG.get(p, ()): continue
            q = pair(x, m.group(1), sp, h)
            if not q or KITH.search(h) or re.fullmatch(r'\d+ ?(\u0448\u0442|\u043f\u0430\u0440|pc).*', q[1]): continue
            o.append((q[0], q[1], i))
        return o
    for l, j in (('2', 0),):
        a, b = spec_left('2', 0), spec_left('3', 1)
        if same: ia, ib = {x[2] for x in a}, {x[2] for x in b}; a = [x for x in a if x[2] in ib]; b = [x for x in b if x[2] in ia]
        ga, gb = {x[2] for x in a}, {x[2] for x in b}; a, b = [x[:2] for x in a], [x[:2] for x in b]
        if a and len(a) != len(b): cnt['cards with unequal spec lines'] += 1; UNEQ.append((p, len(a), len(b)))
        elif a:
            ex = []
            for (n1, v1), (n2, v2) in zip(a, b):
                v1, v2 = (x.replace('<=', '\u2264').replace('>=', '\u2265').replace('<', y).replace('>', z).replace('\u221a', '+').replace('\u2014', '-').replace('\u2013', '-') for x, y, z in ((v1, '\u043c\u0435\u043d\u0435\u0435 ', '\u0431\u043e\u043b\u0435\u0435 '), (v2, '\u043c\u0435\u043d\u0448\u0435 ', '\u043f\u043e\u043d\u0430\u0434 ')))
                if re.search('^(\u0430\u043a\u0441\u0435\u0441\u0441\u0443\u0430\u0440|\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442)', n1, re.I):
                    if not kn: put(BY[3824][0], BY[3824][1], 3824, v1, v2); kn = BY[3824][0]
                    continue
                v1 = '+' if v1.strip().lower() in YES else v1; v2 = '+' if v1 == '+' else v2; z = next((z for rx, z in CANON if re.search(rx, n1.lower())), 0); r, u = BY[z] if isinstance(z, int) and z else z if z else (n1, n2); have = next((n for n in at if key(n) == key(r)), None); h = max(ALL.get(key(r), [(0, 0, '', '')]))
                if have:
                    if all(near(x, nums(at[have][0])) for x in nums(v1)) and nums(v1): continue
                    if at[have][0].strip().lower() in YES: put(have, NM[have][1], at[have][2], v1, v2)
                    elif re.search('^(\u0432\u0435\u0441|\u0433\u0430\u0431\u0430\u0440|\u0440\u0430\u0437\u043c)', have, re.I): cnt['weight or size in the text differs'] += 1; DIFF.append((p, have, at[have][0], v1))
                    elif key(v1) not in key(at[have][0]): put(have, NM[have][1], at[have][2], at[have][0] + '; ' + v1, at[have][1] + '; ' + v2)
                elif h[1]: put(h[2], h[3], h[1], v1, v2)
                elif v1 == '+': fn = BY[FN][0]; o = at.get(fn); put(fn, BY[FN][1], FN, (o[0] + ', ' + r[:1].lower() + r[1:]) if o else cap(r), (o[1] + ', ' + u[:1].lower() + u[1:]) if o else cap(u))
                else: ex.append((cap(r), cap(u), v1, v2))
                cnt['spec line of the text moved'] += 1
            if ex:
                o = at.get(XN[0]); put(XN[0], BY[XN[1]][1], XN[1], '; '.join(([o[0]] if o else []) + [f'{r}: {v}' for r, _, v, _ in ex]), '; '.join(([o[1]] if o else []) + [f'{u}: {v}' for _, u, _, v in ex]))
                new['del'] = [d for d in new['del'] if d['aid'] != XN[1]]
            GONE[p] = [ga, gb]
    for j, l in enumerate('23'):
        t = desc[l]; cut = []; kits = {m.start() for m in K[l]} if kn and len(K['2']) == len(K['3']) else set()
        for i, m in enumerate(li_split(t)):
            x = lx(m.group(1))
            if p in GONE and i in GONE[p][j] or re.sub(r'\W', '', x.replace(',', '').replace('.', '')) in RNG.get(p, ()): cut.append(m); continue
            if m.start() in kits or not x or held(i, l, j, bool(SPECH.search(heading(t, m.start())))): cut.append(m); continue
            if j == 0 and (SPECH.search(heading(t, m.start())) or re.match(r'^[^:]{2,60}:\s*\S*\d', x)): LEFT.append((p, 'spec' if SPECH.search(heading(t, m.start())) else '', x[:400]))
        br = [(a, b) for a, b in br_lines(t) if said(un(t[a:b]), at, j, True) and not re.search(r'[.!?] [A-Z\u0400-\u042f]', un(t[a:b]))]; cut = sorted([(m.start(), m.end()) for m in cut] + (br if len(br) > 1 else []))
        for a, b in reversed(cut): t = t[:a] + re.sub(r'<br\s*/?>\s*', '', ''.join(re.findall(r'</?(?:span|strong|b|em)\b[^>]*>', t[a:b]))) * (t[a:a+3] != '<li') + t[b:]; cnt['lines out of the text ' + l] += 1
        for m in []: t = t[:m.start()] + t[m.end():]; cnt['lines out of the text ' + l] += 1
        for m in reversed(list(re.finditer(r'<table\b.*?</table>\s*', t, re.S | re.I))):
            tn = [z for z in nums(re.sub(r'\u00b0F|\u2109', '', un(m.group(0)))) if z]; allv = nums(' ; '.join(f'{NM[n][j]} {z[j]}' for n, z in at.items()))
            bad = [z for z in tn if not near(z, allv)]
            if len(bad) <= .1 * len(tn): t = t[:m.start()] + '\x00' + t[m.end():]; cut = cut or [(0, 0)]; cnt['table out of the text ' + l] += 1
            elif j == 0: TAB.append((p, len(tn), bad))
        if cut:
            for _ in range(3):
                t = re.sub(r'<(ul|ol)[^>]*>\s*</\1>\s*', '\x00', t)
                t = re.sub(r'(?:<(h\d|p)\b[^>]*>(?:(?!</\1>|</?h\d|<li).){0,160}</\1>|<(strong|b)>[^<]{0,120}</\2>(?:\s*<br\s*/?>)*)\s*\x00', lambda m: '' if len(un(m.group(0))) < 110 else m.group(0).replace('\x00', ''), t, flags=re.S).replace('\x00', '')
            t = re.sub(r'(?:<br\s*/?>\s*){3,}', '<br />\n<br />\n', t).strip()
            new['desc'][l] = t
    if p in MTX: new['desc'] = dict(MTX[p])
    for r in ch:
        v = at[r]
        if r in orig and orig[r][:2] == v[:2]: continue
        o = {'aid': v[2], 'key': '', 'name': r, 'ru': v[0], 'uk': v[1]}
        if not v[2]:
            k = 'new|' + key(r); P['new_attrs'][k] = [r, NM[r][1]]; o['key'] = k
        if r in orig: o['old'] = orig[r][0]
        new['attrs'].append(o)
    if new['attrs'] or new['desc'] or new['del']: P['cards'][p] = new
json.dump(P, open(f'{PD}/plan_{DB}.json', 'w'), ensure_ascii=False); print(json.dumps(cnt, ensure_ascii=False, indent=1), len(P['cards']), 'cards', len(P['new_attrs']), 'new names', 'not translated', len(miss), miss.most_common(12))
open(f'{PD}/conflicts.tsv', 'w').write(''.join('\t'.join(x) + '\n' for x in CONF)); open(f'{PD}/left.tsv', 'w').write(''.join('\t'.join(x) + '\n' for x in LEFT)); print(len(CONF), 'conflicts', len(LEFT), 'lines left')
print('unequal', UNEQ); print('differs', DIFF); print('tables', TAB)
