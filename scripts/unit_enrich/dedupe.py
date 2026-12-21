#!/usr/bin/env python3
"""dedupe.py <dir> <db>: second step after "unit_enrich.php plan": removes duplicates from plan_<db>.json.
- two attributes with one meaning on a card (dup_groups.tsv): the richer one stays, the other is deleted;
- a spec or function in the text that is also an attribute: the line goes out of the text; when the text is more detailed, the
  attribute takes its value first; when the attribute is missing, it is created from the line (known names only);
- lines repeated inside one text; headings, lists and tables left empty.
Kits stay in the text when the text has a kit list (then no kit attribute is added). Needs cards_<db>.json (dump of the cards)."""
import collections, html, json, os, re, sys
D, DB = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(f'{D}/plan_{DB}.json')); P['cards'] = P['cards'] or {}; P['new_attrs'] = P['new_attrs'] or {}; A = json.load(open(f'{D}/cards_{DB}.json')); IDS = P['ids']; CON = json.load(open(f'{D}/content.json'))
P['new_attrs'] = P['new_attrs'] or {}
for l in open(f'{D}/all_attrs_{DB}.tsv'):  # ids of the names used by rules without a number
    c = l.rstrip('\n').split('\t')
    if c[1] in ('Категория безопасности', 'Коэффициент излучения', 'Время отклика', 'Спектральный диапазон', 'Оптическое разрешение (D:S)', 'Разрешение тепловизора'): IDS.setdefault(c[1], int(c[0]))
NAMES = {}
for l in open(f'{HERE}/attr_names.tsv'):
    c = l.rstrip('\n').split('\t'); NAMES[int(c[0])] = c[1]
GR = [[int(i) for i in l.split('\t')[0].split(',')] for l in open(f'{HERE}/dup_groups.tsv') if l[0] != '#']
# label in the text (RU) -> main ls id of the attribute; order matters
NOT = r'(?!.*(?:зажим|жкд|индикатор|пиксел|экран|диспл|упаков|линз|губк|щуп|кабел|пятн|сенсор|матриц|хранен|цвет|изоляц|заземл|короткого|выходн|входн|предохран|лазер))'
SPEC = [(r'^(?:габарит\w*|размер\w*)\b' + NOT, 24), (r'^(?:вес|масса)\b' + NOT, 1714), (r'^(?:питание|источник питания|элемент\w* питания|батаре[яи]|тип батаре\w+)\b' + NOT, 23),
 (r'^(?:измерение )?(?:постоянно(?:е|го) напряжени[ея]|напряжени[ея] постоянного тока|dc напряжение|напряжение dc)\b' + NOT, 12), (r'^(?:измерение )?(?:переменно(?:е|го) напряжени[ея]|напряжени[ея] переменного тока|ac напряжение|напряжение ac)\b' + NOT + r'(?!.*частот)', 13),
 (r'^(?:измерение )?(?:постоянн(?:ый|ого) ток[а]?|dc ток|ток dc|сила постоянного тока)\b' + NOT, 16), (r'^(?:измерение )?(?:переменн(?:ый|ого) ток[а]?|ac ток|ток ac|сила переменного тока)\b' + NOT + r'(?!.*частот)', 17),
 (r'^(?:измерение )?сопротивлени[ея](?: \(ом\))?$', 18), (r'^(?:измерение )?[её]мкост[ьи](?: \(ф\))?$', 19), (r'^(?:измерение )?частот[аы](?: \(гц\))?$|^частотомер$', 20),
 (r'^(?:измерение )?температур[аы](?: \(°?[cс](?:/°?f)?\))?$', 22), (r'^(?:измерение )?индуктивност[ьи]$', 21), (r'^(?:относительная )?скважност[ьи]|^коэффициент заполнения', 51), (r'^(?:разрядность|количество отсчетов|макс\w*\.? показание)', 2663),
 (r'^(?:дисплей|экран|тип дисплея|жк-дисплей)$', 15), (r'^(?:раскрытие|диаметр обхвата|обхват|захват|максимальный диаметр)\b(?!.*кабел)', 2677), (r'^(?:аналоговая )?полоса пропускания$', 82), (r'^(?:количество|число) (?:аналоговых )?каналов$|^каналы$', 92),
 (r'^(?:макс\w*\.? )?частота дискретизации(?: в реальном времени)?$|^дискретизация$', 2680), (r'^(?:макс\w*\.? )?(?:глубина|объем|длина) памяти$', 86), (r'^скорость захвата', 3211), (r'^выходное напряжение$', 67), (r'^выходной ток$', 2348), (r'^(?:общая |макс\w*\.? |выходная )?мощность$', 2986),
 (r'^(?:интерфейс\w*(?: связи)?|интерфейсы подключения)$', 1197), (r'^температура хранения$', 1650), (r'^(?:рабочая температура|температура эксплуатации)$', 4423), (r'^класс лазера$', 576), (r'^тип лазера$', 2763), (r'^длина волны лазера$', 1648),
 (r'^(?:категория безопасности|категория|безопасность|класс безопасности)$', 'Категория безопасности'), (r'^(?:коэффициент )?(?:излучени\w|эмисси\w)', 'Коэффициент излучения'), (r'^(?:время отклика)$', 'Время отклика'), (r'^спектральный диапазон$', 'Спектральный диапазон'),
 (r'^(?:оптическое разрешение|показатель визирования|отношение расстояния)', 'Оптическое разрешение (D:S)'), (r'^(?:выбор диапазона|выбор пределов|диапазон измерений)$', 36), (r'^(?:разрешение тепловизора|ик[- ]разрешение|разрешение ик\w*|разрешение инфракрасного)', 'Разрешение тепловизора')]
FUNC = [(r'прозвонк', 26), (r'(?:тест|проверк)\w*.{0,14}диод|^диод', 27), (r'(?:тест|проверк|измерени)\w*.{0,14}транзистор|^hfe|транзистор\w* hfe', 28), (r'удержани\w.{0,12}(?:данных|показани)|data hold|фиксаци\w.{0,10}показани', 30),
 (r'индикац?\w+.{0,14}(?:низк|разряд|заряд).{0,20}батаре', 33), (r'авто\w*[ -]?(?:отключени|выключени)|автоотключ|спящ', 34), (r'^(?:\w+ )?подсветка(?: (?:экрана|дисплея|жк-дисплея))?$', 35), (r'автоматическ\w+ (?:выбор|переключени)\w*.{0,14}(?:диапазон|предел)', 36), (r'аналогов\w+.{0,12}(?:шкал|гистограмм)', 37),
 (r'(?:макс|max).{0,24}(?:мин|min)|(?:мин|min).{0,24}(?:макс|max)', 38), (r'токов\w+ петл', 57), (r'(?:запис|регистраци|хранени)\w* данных', 59), (r'воспроизведени\w+ (?:предыдущих )?данных', 66), (r'peak hold|пиков\w+ значени|удержани\w+ пиков', 31), (r'защит\w+ от перегруз\w+ до 10', 32), (r'относительн\w+ (?:измерени|режим|значени)|режим относительн', 47), (r'true rms|истинн\w+ (?:средн|rms)', 48), (r'ncv|бесконтактн\w+.{0,20}напряжени', 2675)]
MEAS = [(r'^(?:постоянное напряжение|напряжение постоянного тока)$', [12]), (r'^(?:переменное напряжение|напряжение переменного тока)$', [13]), (r'^постоянное и переменное напряжение$|^переменное и постоянное напряжение$', [12, 13]), (r'^постоянный ток$', [16]), (r'^переменный ток$', [17]),
 (r'^постоянный и переменный ток$|^переменный и постоянный ток$', [16, 17]), (r'^сопротивление$', [18]), (r'^[её]мкость$', [19]), (r'^частота$', [20]), (r'^температура(?: \([^)]*\))?$', [22]), (r'^(?:относительная )?скважность(?: импульсов)?$|^коэффициент заполнения$', [51]), (r'^индуктивность$', [21])]
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t))).replace('\xa0', ' ')).strip(' .;-')
low = lambda t: un(t).lower().replace('ё', 'е')
K = {'к': 1e3, 'М': 1e6, 'Г': 1e9, 'м': 1e-3, 'мк': 1e-6, 'н': 1e-9, 'п': 1e-12}
LATP = str.maketrans({'k': 'к', 'M': 'М', 'G': 'Г', 'm': 'м', 'n': 'н', 'p': 'п'})
K['μ'] = K['µ'] = 1e-6
def nums(s):
    """numbers with the unit prefix applied, so 4000 мкА = 4 мА"""
    s = re.sub(r'(?<=\d)[ \u00a0](?=\d{3}(?!\d))', '', html.unescape(s).replace(',', '.')); o = []
    for v, k in re.findall(r'(\d+(?:\.\d+)?)\s*(?:(мк|[кМГмнпkMGmnpμµ])(?=(?:[ВБ]|А|Ом|Гц|Ф|Гн|Вт|V|A|Ω|Hz|F)(?![а-я])))?', s): o.append(float(v) * K.get(k.translate(LATP), 1))
    return [x for x in o if x]
def inside(a, b):
    """share of the numbers of a that are present in b"""
    if not a: return 1.0
    return sum(any(abs(x - y) <= .012 * max(x, y) for y in b) for x in a) / len(a)
NO = re.compile(r'^(?:нет|не измер|без |-$)', re.I)
rng = lambda v: re.sub(r';\s*±[^;]*', '', v)
MK = {}
for q, z in CON.items():  # maker's values by attribute name
    for ids, r, u, m in z['attrs']:
        for y in ([ids[4:].split('|')[0]] if ids.startswith('NEW:') else [NAMES.get(int(w), '') for w in ids.split(',')]): MK.setdefault(q, {})[y] = (r.replace('<', 'менее ').replace('>', 'более '), u.replace('<', 'менше ').replace('>', 'понад '))
def leafs(t): return list(re.finditer(r'<li[^>]*>((?:(?!<li|<ul|<ol|</li>|<table).)*)</li>|<tr[^>]*>((?:(?!<tr|</tr>).)*)</tr>', t, re.S | re.I))
def parts(m):
    if m.group(1) is not None:
        s = un(m.group(1)); a, c, b = s.partition(':')
        z = re.match(r'^([^:\d]{3,50}?) [\u2013\u2014-] (?=\S*\d|[A-ZА-Я])(.+)$', s)
        if z and (not c or len(z.group(1)) < len(a)): a, c, b = z.group(1), '-', z.group(2)
        return (a.strip(), b.strip()) if c and len(a) < 60 and b.strip() else (s, '')
    c = [un(x) for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', m.group(2), re.S | re.I)]
    return (c[0], c[1]) if len(c) == 2 else (' | '.join(c), None)
def tidy(t):
    p = None
    while p != t:
        p = t
        t = re.sub(r'<(ul|ol)[^>]*>\s*</\1>', '', t, flags=re.I)
        t = re.sub(r'<li[^>]*>(?:(?!<li|</li>).){0,120}?:?\s*(?:</strong>|</b>)?\s*</li>', lambda m: '' if re.search(r':\s*$', un(m.group(0))) or not un(m.group(0)) else m.group(0), t, flags=re.S | re.I)
        t = re.sub(r'<(tbody|thead)[^>]*>\s*</\1>', '', t, flags=re.I)
        t = re.sub(r'<table[^>]*>(?:(?!</table>).)*</table>', lambda m: m.group(0) if any(len(re.findall(r'<t[dh]', r, re.I)) > 1 for r in re.findall(r'<tr.*?</tr>', m.group(0), re.S | re.I)) else '', t, flags=re.S | re.I)
        t = re.sub(r'<tr[^>]*>\s*<t[dh][^>]*colspan[^>]*>(?:(?!</tr>).)*</tr>\s*(?=<tr[^>]*>\s*<t[dh][^>]*colspan|</tbody|</table|</thead)', '', t, flags=re.S | re.I)
        t = re.sub(r'<(h[1-6])[^>]*>(?:(?!</\1>).)*</\1>\s*(?:<br\s*/?>|&nbsp;|\s)*(?=<h[1-6]|$)', '', t, flags=re.S | re.I)
        t = re.sub(r'<p[^>]*>(?:\s|&nbsp;|<br\s*/?>)*</p>', '', t, flags=re.I)
        t = re.sub(r'<p[^>]*>\s*(?:<(?:strong|b)>)?(?:Технические характеристики|Технічні характеристики|Функциональные возможности|Функціональні можливості|Функции|Функції)[^<]{0,80}:?\s*(?:</(?:strong|b)>)?:?\s*</p>\s*(?=<h|<p|$)', '', t, flags=re.I)
    return re.sub(r'\n{3,}', '\n\n', t).strip()
n = collections.Counter(); LOG = []; new_names = P['new_attrs']
def key_of(k): return NAMES[k] if isinstance(k, int) else k
for pid in sorted(set(P['cards']) | set(A), key=int):
    x = A[pid]; c = P['cards'].get(pid); ops = list(c['attrs']) if c else []
    at = {v['2'][0] if '2' in v else '': [v.get('2', ['', ''])[1], v.get('3', ['', ''])[1], int(i), None] for i, v in (x['a'].items() if x['a'] else [])}  # name -> ru, uk, id, op
    for o in ops: at[o['name']] = [o['ru'], o['uk'], o['aid'], o]
    ru, uk = (c['desc'].get('2') if c and c['desc'] else None) or x['d']['2']['description'], (c['desc'].get('3') if c and c['desc'] else None) or x['d']['3']['description']
    o0 = (ru, uk); dele = []
    def group(k):
        g = next((g for g in GR if k in g), [k]) if isinstance(k, int) else [k]
        return [key_of(i) for i in g if key_of(i) in at]
    # 1. attributes with one meaning
    for g in GR:
        h = list(dict.fromkeys(key_of(i) for i in g if key_of(i) in at))
        if len(h) < 2: continue
        best = max(h, key=lambda q: (bool(at[q][3]), len(nums(at[q][0])), len(at[q][0]), -h.index(q)))
        for q in h:
            if q == best: continue
            if at[q][3]: ops.remove(at[q][3])
            if at[q][2] and any(int(i) == at[q][2] for i in (x['a'] or {})): dele.append({'aid': at[q][2], 'name': q, 'old': at[q][0], 'kept': best})
            del at[q]; n['duplicate attributes removed'] += 1
    kit_in_text = re.search(r'<(h\d|strong|b)[^>]*>[^<]*комплект', ru, re.I) and 'desc' not in CON.get(pid, {})
    if kit_in_text and 'Комплектация' in at and at['Комплектация'][3]: ops.remove(at['Комплектация'][3]); del at['Комплектация']; n['kit attribute not added, the kit is in the text'] += 1
    # 2. lines of the text
    lr, lu = leafs(ru), leafs(uk)
    if len(lr) != len(lu): n['texts with different RU/UK lists, skipped'] += 1
    else:
        cut = []; seen = {}; kit = False; pos = [m.start() for m in re.finditer(r'<(?:h\d|p|strong)[^>]*>[^<]{0,60}(?:комплект|аксессуар)', ru, re.I)]; heads = [m.start() for m in re.finditer(r'<h\d', ru, re.I)]
        def in_kit(i):
            q = [z for z in pos if z < i]
            return bool(q) and not any(q[-1] + 3 < h < i for h in heads)
        for i, (a, b) in enumerate(zip(lr, lu)):
            if in_kit(a.start()): continue
            (l1, v1), (l2, v2) = parts(a), parts(b)
            if v1 is None or v2 is None or not l1: continue
            if v1 in ('√', '✓', '✔') : v1 = v2 = '+'
            if bool(v1) != bool(v2): continue  # the value is missing in one language
            kx = low(l1) + '|' + low(v1)
            if len(kx) > 8 and kx in seen: cut.append(i); n['repeated lines in one text'] += 1; continue
            seen[kx] = 1; L = low(l1)
            if v1 == '' or v1 in ('+', 'есть', 'Есть', 'да', 'Да'):
                m = next((k for r, k in MEAS if re.search(r, L)), None)
                if m and v1 == '':
                    if len(m) == 1 and not group(m[0]):
                        nm = NAMES[m[0]]; o = {'aid': IDS[nm], 'key': '', 'ru': 'Есть', 'uk': 'Є', 'name': nm}; ops.append(o); at[nm] = ['Есть', 'Є', IDS[nm], o]; n['attributes created from the text'] += 1
                    if all(group(k) and not NO.search(at[group(k)[0]][0]) for k in m): cut.append(i); n['function lines moved out of the text'] += 1
                    continue
                q = [[k for r, k in FUNC if re.search(r, z)] for z in re.split(r'\s*/\s*', L)]
                if len(q) > 1 and all(len(z) == 1 and group(z[0]) for z in q) and not re.search('ручн', L): cut.append(i); n['function lines moved out of the text'] += 1; continue
                f = [k for r, k in FUNC if re.search(r, L)] if len(L) < 75 and (not re.search(r'\d', L) or re.search('4-20|4~20|до 10', L)) else []
                if len(f) == 1:
                    k = f[0]; g = group(k)
                    if not g:
                        val = ('Автоматический', 'Автоматичний') if k == 36 else ('+', '+'); nm = NAMES[k]
                        o = {'aid': IDS[nm], 'key': '', 'ru': val[0], 'uk': val[1], 'name': nm}; ops.append(o); at[nm] = [*val, IDS[nm], o]; n['attributes created from the text'] += 1
                    elif NO.search(at[g[0]][0]): LOG.append((pid, l1, v1, at[g[0]][0], 'function against the attribute')); continue
                    cut.append(i); n['function lines moved out of the text'] += 1
                elif not f and L in {low(q) for q in at}: cut.append(i); n['function lines moved out of the text'] += 1
                continue
            k = next((k for r, k in SPEC if re.search(r, L)), None)
            if k is None: k = next((q for q in at if low(q) == L), None); g = [k] if k else []
            else: g = group(k)
            v1, v2 = v1.replace('<', 'менее ').replace('  ', ' '), v2.replace('<', 'менше ').replace('  ', ' ')
            if k is None or k in at and low(at[k][0]) in ('+', 'есть', 'да') and len(v1) < 80:  # "Автоотключение: 15 мин" and the attribute says only "+"
                f = [z for r, z in FUNC if re.search(r, L)]; h = group(f[0]) if len(f) == 1 else []
                if h and low(at[h[0]][0]) in ('+', 'есть', 'да'):
                    o = at[h[0]][3] or {'aid': at[h[0]][2], 'key': '', 'name': h[0], 'old': at[h[0]][0]}
                    if not at[h[0]][3]: ops.append(o)
                    if len(v1) > 79 or '>' in v1: continue
                    o['ru'], o['uk'] = v1, v2; at[h[0]] = [v1, v2, at[h[0]][2], o]; cut.append(i); n['attributes made more detailed from the text'] += 1; continue
            if k is None: continue
            name = g[0] if g else key_of(k); a1 = nums(v1)
            if not g:
                if name not in IDS and name not in {z[0] for z in new_names.values()} or len(v1) > 250: continue
                w1, w2 = v1, v2
                if name == 'Вес, г' or re.search(r', (?:мм|Вт|Нм)$', name):
                    z = re.fullmatch(r'\D{0,3}(\d[\d\s.,]*)\s*(г|гр|кг|мм|Вт|нм)\.?(?:\s*\(.*\))?', v1)
                    if not z: continue
                    w1 = z.group(1).strip().replace('.', ','); w1 = f'{float(w1.replace(",", ".").replace(" ", "")) * 1000:g}'.replace('.', ',') if z.group(2) == 'кг' else w1; w2 = w1
                if re.search('[<>]', w1 + w2) or re.search('[іїєґ]', w1.lower()) or re.search('[ыэъё]', w2.lower()): continue
                o = {'aid': IDS.get(name, 0), 'key': next((q for q, z in new_names.items() if z[0] == name), ''), 'ru': w1, 'uk': w2, 'name': name}; ops.append(o); at[name] = [w1, w2, o['aid'], o]; cut.append(i); n['attributes created from the text'] += 1; continue
            t = at[name]; b1 = nums(t[0])
            if 'Вес, г' == name and 'кг' in v1: a1 = [z * 1000 for z in a1]
            if not a1:
                if low(v1) in low(t[0]) or not b1 and low(t[0]) in ('+', 'есть', 'да'): cut.append(i); n['spec lines moved out of the text'] += 1
                continue
            if inside(a1, b1) >= .99: cut.append(i); n['spec lines moved out of the text'] += 1; continue
            if (inside(b1, a1) >= .99 or low(t[0]) in ('есть', '+', 'да')) and len(v1) <= 250 and not re.search('[<>]', v1 + v2) and not re.search('[іїєґ]', v1.lower()) and not re.search('[ыэъё]', v2.lower()) and not re.search(r', (?:г|мм|Вт|Нм|кг)$', name):
                o = t[3] or {'aid': t[2], 'key': '', 'name': name, 'old': t[0]}
                if not t[3]: ops.append(o)
                o['ru'], o['uk'] = v1, v2; at[name] = [v1, v2, t[2], o]; cut.append(i); n['attributes made more detailed from the text'] += 1; continue
            # the text and the attribute differ: the one that agrees with the maker stays
            mk = MK.get(pid, {}).get(name) or next((MK.get(pid, {}).get(q) for q in ([key_of(z) for z in next((h for h in GR if k in h), [k])] if isinstance(k, int) else [k]) if MK.get(pid, {}).get(q)), None)
            if mk and k not in (67, 2348) and nums(rng(mk[0])):
                want = nums(rng(mk[0])); ta, tt = inside(want, b1) >= .6, inside(want, a1) >= .6; unit = re.search(r', (?:г|мм|Вт|Нм|кг)$', name)
                if ta or unit: cut.append(i); n['wrong or poorer line removed from the text'] += 1; LOG.append((pid, l1, v1, t[0], 'removed, attribute agrees with the maker')); continue
                w = (v1, v2) if tt and len(v1) <= 250 and not re.search('[<>]', v1 + v2) else (mk[0], mk[1])
                o = t[3] or {'aid': t[2], 'key': '', 'name': name, 'old': t[0]}
                if not t[3]: ops.append(o)
                o['ru'], o['uk'] = w; at[name] = [w[0], w[1], t[2], o]; cut.append(i); n['wrong attribute corrected'] += 1; LOG.append((pid, l1, v1, t[0] + ' => ' + w[0], 'attribute corrected')); continue
            LOG.append((pid, l1, v1, t[0], 'different'))
        if cut:
            for i in reversed(cut): ru = ru[:lr[i].start()] + ru[lr[i].end():]; uk = uk[:lu[i].start()] + uk[lu[i].end():]
            ru, uk = tidy(ru), tidy(uk)
    if (ru, uk) != o0 or dele or c or ops:
        if not c: c = P['cards'][pid] = {'before': P['states'][pid], 'desc': {}, 'attrs': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
        c['attrs'] = ops; c['del'] = dele
        if (ru, uk) != o0: c['desc'] = {'2': ru, '3': uk}; n['texts changed'] += 1
        LEFT = len(un(ru)); 
        if LEFT < 150: n['text left shorter than 150'] += 1; LOG.append((pid, 'SHORT', str(LEFT), un(ru)[:100], x['d']['2']['name']))
json.dump(P, open(f'{D}/plan_{DB}.json', 'w'), ensure_ascii=False)
open(f'{D}/dedupe_{DB}.tsv', 'w').write(''.join('\t'.join(map(str, l)) + '\n' for l in LOG))
print(json.dumps(n, ensure_ascii=False, indent=1)); print(collections.Counter(l[-1] if l[1] != 'SHORT' else 'short' for l in LOG))
