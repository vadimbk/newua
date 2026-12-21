#!/usr/bin/env python3
"""move_rest.py <dir> <db>: third step, after dedupe.py: every "name: value" line still in the text goes to the attributes of the card.
An attribute of the shop with this name, or a new one when the name is on 3+ cards (the rule the owner chose for YATO); rarer
ones together into "Дополнительные характеристики". Kits, prose and advantages stay in the text."""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); D, DB = sys.argv[1:3]
src = open(f'{HERE}/dedupe.py').read().split('n = collections.Counter(); LOG')[0]
exec(compile(src, 'dedupe.py', 'exec'))  # P, A, IDS, leafs, parts, tidy, nums, inside, low, un ...
key = lambda s: re.sub(r"[\s,.:;'\"`()/\-]+", '', s.lower()).replace('ё', 'е')
ALL = collections.defaultdict(list); BYID = {}
for l in open(f'{D}/all_attrs_{DB}.tsv'):
    c = l.rstrip('\n').split('\t'); ALL[key(c[1])].append((int(c[3]), int(c[0]), c[1], c[2])); BYID[int(c[0])] = (c[1], c[2])
CANON = [(r'^размер\w* (?:жк[- ]?)?(?:диспле\w+|экрана|жкд)$', ('Размер дисплея', 'Розмір дисплея')), (r'^сертифик(?:аты?|ация)$|^соответствие стандартам$', ('Сертификация', 'Сертифікація')),
 (r'^частотн(?:ая характеристика|ый диапазон|ый отклик) переменного тока$|^частота переменного тока$', ('Частотный диапазон переменного тока', 'Частотний діапазон змінного струму')),
 (r'^частотн(?:ая характеристика|ый диапазон|ый отклик) переменного напряжения$|^частота переменного напряжения$', ('Частотный диапазон переменного напряжения', 'Частотний діапазон змінної напруги')),
 (r'^точность(?: измерени[йя])?$', ('Точность измерения', 'Точність вимірювання')), (r'^погрешность(?: измерени[йя])?$', ('Погрешность измерения', 'Похибка вимірювання')), (r'^разрешение$', ('Разрешение', 'Роздільна здатність')),
 (r'^разрешение (?:дисплея|экрана)$', ('Разрешение дисплея', 'Роздільна здатність дисплея')), (r'^(?:масса|вес) (?:с упаковкой|упаковки|брутто)$', 534), (r'^(?:макс\w*\.? )?(?:раскрыти[ея]|диаметр раскрыва|обхват)\w* (?:губок|клещей|губок клещей)$', 2677),
 (r'^(?:удароустойчивость|тест на падение|испытание на падение|устойчивость к падению)$', ('Устойчивость к падению', 'Стійкість до падіння')), (r'^(?:диапазон рабочих температур|рабочий диапазон температур)$', 4423), (r'^(?:диапазон температур хранения)$', 1650),
 (r'^(?:хранение данных|запись данных|память данных)$', ('Хранение данных', 'Зберігання даних')), (r'^(?:гарантия)$', None),
 (r'^категория (?:безопасности|перенапряжения|измерени[йя])(?: \(cat\))?$|^безопасность$', ('Категория безопасности', 'Категорія безпеки')), (r'^диапазон постоянного напряжения$', 12), (r'^диапазон переменного напряжения$', 13), (r'^диапазон постоянного тока$', 16), (r'^диапазон переменного тока$', 17),
 (r'^(?:цветовые )?палитры$', ('Цветовые палитры', 'Колірні палітри')), (r'^loz acv', ('LoZ ACV', 'LoZ ACV')), (r'^(?:рабочая )?высота(?: над уровнем моря)?$', ('Рабочая высота над уровнем моря', 'Робоча висота над рівнем моря')), (r'^фильтр (?:низких|нижних) частот', ('Фильтр нижних частот', 'Фільтр нижніх частот')),
 (r'^(?:поле зрения|угол обзора)(?: \(fov\))?$', 288), (r'^длина волны лазера$', 1648)]
STAY = re.compile(r'^(?:высок|низк|быстр|удобн|гибк|универсальн|богат|широк|мощн(?!ост)|надежн|расширен|больш|интеллект|профессион|компактн|превосход|отличн|уникальн|многофункц|новы|синхронн|автономн|автоматизир|прочие примен|управление и|реагирование|по для|аксессуар|комплект|опци|инструкци|руководств|чехол|сумк|футляр|щуп|измерительные (?:щуп|провод|зажим)|кабель|usb[- ]кабель|диск|ремеш|примечан|внимание|применение|область применен|преимуществ|особенност|модел|артикул|производитель|бренд|страна|гарантия|серия)', re.I)
QTY = re.compile(r'^(?:по )?\d+ ?(?:шт|пар|компл|ед\.|pc)|^(?:one|1)$|\(\d+ ?шт', re.I)
CTX = re.compile(r'^(?:общие|основные|технические|прочие|дополнительные|электрические|измерени[ея]$|характеристик|функции|функциональн|особенност|специальные|параметр|specif)', re.I)
def parent(t, i):
    """label of the <li> that holds the leaf at i, '' at the top level"""
    st = []
    for m in re.finditer(r'<(/?)li\b[^>]*>', t[:i], re.I):
        if m.group(1): st and st.pop()
        else: st.append(m.end())
    if not st: return ''
    z = un(re.split(r'<(?:ul|ol|li)\b', t[st[-1]:], 1, flags=re.I)[0]); return z if len(z) < 70 else z[:0] + '\x00'
def caption(t, i):
    """plain line right above the list: '</ul> Режим CV <ul><li>Диапазон: ...'"""
    j = t.rfind('<ul', 0, i)
    if j < 0 or '</ul' in t[j:i]: return ''
    h = re.sub(r'(?:<[^>]+>|&nbsp;|\s)+$', '', t[:j]); z = h[h.rfind('>') + 1:].strip(); z = z if '<li' not in h[h.rfind('<'):] else ''
    return z if 3 < len(un(z)) < 70 else ''
n = collections.Counter(); CAPS = collections.defaultdict(lambda: ([], [])); W = {}; CNT = collections.Counter(); UKN = collections.defaultdict(collections.Counter); RUN = collections.defaultdict(collections.Counter)
def text(pid, l):
    c = P['cards'].get(pid); d = c['desc'] if c and c['desc'] else {}
    return d.get(l) or A[pid]['d'][l]['description']
clean = lambda v, ru: re.sub(r'\s+', ' ', v.replace('√', '+').replace('✓', '+').replace('✔', '+').replace('<', 'менее ' if ru else 'менше ').replace('>', 'более ' if ru else 'понад ')).strip(' ;,.')
cap = lambda s: s[:1].upper() + s[1:]
for pid in A:
    ru, uk = text(pid, '2'), text(pid, '3'); a, b = leafs(ru), leafs(uk)
    if len(a) != len(b): n['texts with different lists, skipped'] += 1; continue
    kits = [m.start() for m in re.finditer(r'<(?:h\d|p|strong|b)[^>]*>[^<]{0,60}(?:комплект|аксессуар|поставк)', ru, re.I)]; heads = [m.start() for m in re.finditer(r'<h\d', ru, re.I)]; L = []; seen = collections.Counter()
    for i, (m, w) in enumerate(zip(a, b)):
        q = [z for z in kits if z < m.start()]
        if q and not any(q[-1] + 3 < h < m.start() for h in heads): continue
        (l1, v1), (l2, v2) = parts(m), parts(w)
        if not v1 or not v2 or not l1 or not l2: continue
        if len(l1) > 60 or len(v1) > 220 or QTY.search(v1) or STAY.search(low(l1)) or not re.search('[а-яa-z]{2}|^\\d+ ?[вv]$', low(l1)): continue
        if not re.search(r'\d', v1) and len(v1) > 60: continue
        if re.search('[іїєґ]', (l1 + v1).lower()) or re.search('[ыэъё]', (l2 + v2).lower()): n['wrong language, stays'] += 1; continue
        p1, p2 = parent(ru, m.start()), parent(uk, w.start())
        if '\x00' in (p1, p2): continue
        p1, p2 = p1.rstrip(': '), p2.rstrip(': ')
        if p1 and (CTX.search(p1) or not p2): p1 = p2 = ''
        l1, l2 = re.sub(r'^Пункт\s+', '', l1.strip(' *•')), re.sub(r'^Пункт\s+', '', l2.strip(' *•'))
        if v1 in ('-', '+/-') or low(l1) in ('х', 'x'): continue
        L.append([i, cap(l1.strip(' *•')), clean(v1, 1), cap(l2.strip(' *•')), clean(v2, 0), p1, p2]); seen[low(l1) if not p1 else low(p1) + low(l1)] += 1
    for z in L:  # a name repeated in the card takes the line above its list
        if not z[5] and seen[low(z[1])] > 1:
            q1, q2 = caption(ru, a[z[0]].start()), caption(uk, b[z[0]].start())
            if q1 and q2 and not CTX.search(low(q1)) and not re.search('[іїєґ]', q1.lower()): z[5], z[6] = un(q1).rstrip(': '), un(q2).rstrip(': '); CAPS[pid][0].append(q1); CAPS[pid][1].append(q2); n['context from the line above'] += 1
    G = collections.OrderedDict()  # entries: (name ru, name uk) -> [lines, value ru, value uk]
    for i, l1, v1, l2, v2, p1, p2 in L:
        if p1: k = (cap(p1), cap(p2)); t1, t2 = f'{l1[:1].lower() + l1[1:]}: {v1}', f'{l2[:1].lower() + l2[1:]}: {v2}'
        elif re.fullmatch(r'\d[\d.,]* ?[ВV]', l1): k = ('Измерение сопротивления изоляции', 'Вимірювання опору ізоляції'); t1, t2 = f'{l1}: {v1}', f'{l2}: {v2}'
        else: k = (l1, l2); t1, t2 = v1, v2
        if not p1 and seen[low(l1)] > 1 and k == (l1, l2) and not re.search(r'температ|напряж|ток|сопротивл|емкост|частот', low(l1)): n['repeated name without a context, stays'] += 1; continue
        g = G.setdefault(k, [[], [], []]); g[0].append(i)
        if t1 not in g[1]: g[1].append(t1); g[2].append(t2)
    E = []
    for (r, u), (ix, x1, x2) in G.items():
        v1, v2 = '; '.join(x1), '; '.join(x2)
        if len(v1) > (900 if r == 'Измерение сопротивления изоляции' else 330): n['too long, stays'] += 1; continue
        c = next((z for rx, z in CANON if re.search(rx, low(r))), 0)
        if c is None: continue
        if isinstance(c, int) and c: r, u = BYID[c]
        elif c: r, u = c
        E.append([ix, r, u, v1, v2]); CNT[key(r)] += 1; UKN[key(r)][u] += 1; RUN[key(r)][r] += 1
    W[pid] = (E, a, b, ru, uk)
new = {z[0]: k for k, z in P['new_attrs'].items()}; made = {}
def resolve(r, u):
    """-> (id, name ru, name uk) or None when the name is too rare"""
    k = key(r); h = ALL.get(k, [])
    ex = [z for z in h if key(z[3]) == key(u)] or [z for z in h if key(z[2]) != 'разрешение']
    if ex: z = max(ex); return z[1], z[2], z[3]
    nm = next((q for q in new if key(q) == k), None)
    if nm: return 0, nm, P['new_attrs'][new[nm]][1]
    if CNT[k] < 3 or len(r) > 60: return None
    r, u = RUN[k].most_common(1)[0][0], UKN[k].most_common(1)[0][0]
    pk = 'rest|' + k; P['new_attrs'][pk] = [r, u]; new[r] = pk; made[r] = CNT[k]; return 0, r, u
X = ('Дополнительные характеристики', 'Додаткові характеристики'); XID = max(ALL[key(X[0])])[1]
for pid, (E, a, b, ru, uk) in W.items():
    if not E: continue
    x = A[pid]; c = P['cards'].get(pid)
    if not c: c = P['cards'][pid] = {'before': P['states'][pid], 'desc': {}, 'attrs': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
    gone = {str(z['aid']) for z in c.get('del') or []}
    at = {v['2'][0]: [v['2'][1], v['3'][1], int(i), None] for i, v in (x['a'].items() if x['a'] else []) if '2' in v and '3' in v and i not in gone}
    for o in c['attrs']: at[o['name']] = [o['ru'], o['uk'], o['aid'], o]
    cut = []; ex1 = []; ex2 = []
    def put(name, aid, r, u, old=None):
        o = at[name][3] if name in at and at[name][3] else {'aid': aid, 'key': new.get(name, ''), 'name': name}
        if name not in at or not at[name][3]: c['attrs'].append(o)
        if old is not None: o['old'] = old
        o['ru'], o['uk'] = r, u; at[name] = [r, u, aid, o]
    for ix, r, u, v1, v2 in E:
        z = resolve(r, u)
        if not z: ex1.append(f'{r}: {v1}'); ex2.append(f'{u}: {v2}'); cut += ix; n['rare, into the common attribute'] += 1; continue
        aid, nr, nu = z
        if re.search(', [Нн]м$', nr): v1, v2 = re.sub(r'\s*нм$', '', v1), re.sub(r'\s*нм$', '', v2)
        tw = next((q for q in at if q != nr and nums(v1) and low(at[q][0]) == low(v1) and {w[:5] for w in low(q).split() if len(w) > 4} & {w[:5] for w in low(r).split() if len(w) > 4} - {'перем', 'посто', 'выход', 'входн', 'макси', 'миним'}), None)
        if tw and not ({'перем', 'посто', 'выход', 'входн'} & {w[:5] for w in low(tw).split()} ^ {'перем', 'посто', 'выход', 'входн'} & {w[:5] for w in low(r).split()}): cut += ix; n['same value under a similar name'] += 1; continue
        have = next((q for q in at if key(q) == key(nr)), None)
        if not have: put(nr, aid, v1, v2); n['new attribute rows'] += 1
        else:
            t = at[have]; m1, m2 = nums(v1), nums(t[0])
            if low(v1) in low(t[0]) or m1 and inside(m1, m2) >= .99: n['already in the attributes'] += 1
            elif low(t[0]) in ('+', 'есть', 'да', 'є') or m2 and inside(m2, m1) >= .99: put(have, t[2], v1, v2, t[0]); n['attribute made more detailed'] += 1
            elif re.search(r'^(?:вес|масса|габарит|размер|гарант|назначен|тип\b|вид\b)|, (?:мм|г|кг|Вт|м)$', nr, re.I): n['differs, stays in the text'] += 1; continue
            elif len(t[0]) + len(v1) < 330: put(have, t[2], f'{t[0]}; {v1}', f'{t[1]}; {v2}', t[0]); n['joined to the attribute'] += 1
            else: continue
        cut += ix
    if ex1:
        t = at.get(X[0]); put(X[0], XID, '; '.join(([t[0]] if t else []) + ex1), '; '.join(([t[1]] if t else []) + ex2), t[0] if t else None)
    for i in sorted(set(cut), reverse=True): ru = ru[:a[i].start()] + ru[a[i].end():]; uk = uk[:b[i].start()] + uk[b[i].end():]
    for q, w in enumerate(CAPS[pid]):
        for z in set(w):
            f = lambda t: re.sub(r'(?:<(?:strong|b|p|span)[^>]*>\s*)*' + re.escape(z) + r'(?:</?(?:strong|b|p|span|br)[^>]*>|&nbsp;|\s)*<ul[^>]*>\s*</ul>', '', t)
            if q == 0: ru = f(ru)
            else: uk = f(uk)
    c['desc'] = {'2': tidy(ru), '3': tidy(uk)}; n['texts changed'] += 1; n['lines moved'] += len(set(cut))
json.dump(P, open(f'{D}/plan_{DB}.json', 'w'), ensure_ascii=False)
print(json.dumps(n, ensure_ascii=False, indent=1)); print(len(made), 'new names:', '; '.join(f'{k} x{v}' for k, v in sorted(made.items(), key=lambda z: -z[1])[:300])[:5500])
