"""spec_resolve.py <dump.json> <out dir>: the specification lines spec_move.py left in the text (value differs from the attribute,
sections of one device), decided by hand 2026-12-22 against the supplier pages (facts.json) and the card name.
Rule: the value that agrees with the supplier and the card name is right; a wrong attribute is corrected, a text line that only
repeats an attribute in other words goes out. Sections of a station become attributes named by the unit (паяльник, фен, ИК-лампа).
Output content.json for tcom_enrich.php; the UK names of new attributes were translated by AI Studio (spec6/tr_raw_names.txt)."""
import html, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); DUMP, OUT = sys.argv[1:3]
src = open(os.path.join(HERE, 'spec_move.py')).read(); src = src[:src.index('C, lines, review = {}')]
src = src.replace("DUMP, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)", "").replace("HERE = os.path.dirname(os.path.abspath(__file__))", "")
exec(src)   # units(), remove(), tidy(), plain(), digits() of spec_move.py
P = json.load(open(DUMP))

def attr(pid, ru_name):
    """the RU / UK name pair of an attribute the card already has"""
    for a in P[pid]['attrs']:
        if a[1] == ru_name: return a[1], a[2]
    raise SystemExit('%s: no attribute %s' % (pid, ru_name))

# pid -> (RU line starts to remove, attribute rows [RU name, UK name, RU value, UK value]); the UK line is the one with the same digits
D = {
    '2875': (['Подсветка:'], [['Подсветка', 'Підсвічування', 'светодиодная, 2 светодиода', 'світлодіодне, 2 світлодіоди']]),
    '7790729': (['Подсветка:'], [['Подсветка', 'Підсвічування', '12 светодиодов', '12 світлодіодів']]),
    '895823': (['Напряжение питания:'], []), '897689': (['Фокус:'], []), '898302': (['Напряжение питания:'], []),
    '898303': (['Напряжение питания:'], []), '898304': (['Напряжение питания:'], []), '7798752': (['Напряжение питания:'], []),
    '7790436': (['Напряжение питания:'], [['Питание', 'Живлення', '220-240 В', '220-240 В']]),
    '7792476': (['Размеры:'], []), '7806833': (['Сечение жилы:'], []), '7806834': (['Сечение жилы:'], []), '7806837': (['Сечение жилы:'], []),
    '7807780': (['Сечение жилы:'], []), '7807540': (['Напряжение питания:'], []), '7817136': (['Размеры:'], []), '7806428': (['Температура нагрева:'], []),
    '7796824': (['Автоматический выбор тока'], []),
    '7806429': (['Температура нагрева:'], [['Температурный диапазон', 'Температурний діапазон', '+100...+450°C', '+100...+450°C']]),
    '7811155': (['Номинальный ток:'], [['Номинальный ток, А', 'Номінальний струм, А', '32', '32']]),
    '7799961': (['Внутренний диаметр:'], [['Внутренний диаметр, мм', 'Внутрішній діаметр, мм', '2,1', '2,1']]),
    '7796918': (['Мощность:'], [['Максимальная мощность', 'Максимальна потужність', '150 Вт', '150 Вт']]),
    '7798745': (['Размеры:'], [['Размеры', 'Розміри', '230x90x37 мм', '230x90x37 мм'], ['Вес', 'Вага', '310 г', '310 г']]),
    '7807528': (['Коэффициент усадки:'], [['Продольная усадка', 'Поздовжня усадка', 'не более 8%', 'не більше 8%']]),
    '7807529': (['Коэффициент усадки:'], [['Продольная усадка', 'Поздовжня усадка', 'не более 8%', 'не більше 8%']]),
    '7807530': (['Коэффициент усадки:'], [['Продольная усадка', 'Поздовжня усадка', 'не более 8%', 'не більше 8%']]),
}
UKONLY = {'7806499': ["Об'єктив:"]}
# a UK paragraph that is only the same characteristic written as a sentence (the RU text has it as a line)
UKPARA = {'7806428': r'<p>Температура нагрівання від \+100 до \+500°C\. Потужність станції - 1000 Вт\.</p>',
          '7806429': r'<p>Температура нагрівання від \+100 до \+450°C\. Потужність станції - 600 Вт\.</p>',
          '7798745': r'<p>Розміри: 230 х 90 х 37 мм\.</p>'}   # a UK line whose RU twin the card does not have; the attribute holds it
# sections of one station: the block goes, the values become attributes of the unit
SECT = {
    '895798': ([['Мощность фена', 'Потужність фену', '650 Вт', '650 Вт'], ['Диапазон температур термофена', 'Діапазон температур термофена', '+100...+450°C', '+100...+450°C'],
                ['Стабилизация температуры фена', 'Стабілізація температури фена', '15°C', '15°C'], ['Мощность паяльника, Вт', 'Потужність паяльника, Вт', '50', '50'],
                ['Диапазон температур паяльника', 'Діапазон температур паяльника', '+200...+480°C', '+200...+480°C'],
                ['Стабилизация температуры паяльника', 'Стабілізація температури паяльника', '±10°C', '±10°C']],
               (r'<h2>Технические характеристики:</h2>\s*<ul>.*?</ul>', ''), (r'<h2>Технічні характеристики:</h2>\s*<ul>.*?</ul>', '')),
    '904241': ([['Диапазон температур ИК-лампы', 'Діапазон температур ІЧ-лампи', '+50...+350°C', '+50...+350°C'],
                ['Стабилизация температуры ИК-лампы', 'Стабілізація температури ІЧ-лампи', '±1°C', '±1°C'],
                ['Площадь нагрева ИК-лампы', 'Площа нагрівання ІЧ-лампи', '30x30 мм', '30x30 мм'],
                ['Мощность нижнего подогрева, Вт', 'Потужність нижнього підігріву, Вт', '600', '600'],
                ['Площадь нижнего подогрева', 'Площа нижнього підігріву', '130x130 мм', '130x130 мм'],
                ['Мощность паяльника, Вт', 'Потужність паяльника, Вт', '75', '75'],
                ['Диапазон температур паяльника', 'Діапазон температур паяльника', '+200...+480°C', '+200...+480°C'],
                ['Стабилизация температуры паяльника', 'Стабілізація температури паяльника', '±1°C', '±1°C'],
                ['Нагреватель паяльника', 'Нагрівач паяльника', 'керамический', 'керамічний'], ['Тип дисплея', 'Тип дисплея', 'ЖК', 'РК']],
               (r'\s*<br\s*/>\s*Секция инфракрасной лампы:</li>.*?</ul>', '</li>\n</ul>\n<p>Станция объединяет преднагреватель, инфракрасную лампу и паяльник.</p>'),
               (r'\s*<br\s*/>\s*Секція інфрачервоної лампи:</li>.*?</ul>', "</li>\n</ul>\n<p>Станція об'єднує переднагрівач, інфрачервону лампу та паяльник.</p>")),
}
# an attribute with a wrong value that the corrected row replaces under another name (unit folded): deleted
DELN = {'7806429': ['Температурный диапазон']}
C = {}
for pid, (starts, rows) in D.items():
    c = P[pid]; dr, du = html.unescape(c['desc']['2']), html.unescape(c['desc']['3'])
    R, U = units(dr), units(du); rm_r, rm_u = [], []
    for st_ in starts:
        hit = [a for a in R if (a[1] + ': ' + a[2]).startswith(st_)]
        if len(hit) != 1: raise SystemExit('%s: %d RU lines start with %s' % (pid, len(hit), st_))
        a = hit[0]; rm_r.append(a[0]); tw = [b for b in U if digits(b[2]) == digits(a[2]) and b[0] not in rm_u]
        if tw: rm_u.append(tw[0][0])
    nu = tidy(remove(du, rm_u))
    if pid in UKPARA:
        nu2 = re.sub(UKPARA[pid], '', nu, count=1)
        if nu2 == nu: raise SystemExit(pid + ': UK paragraph not found')
        nu = nu2
    C[pid] = {'desc': {'2': tidy(remove(dr, rm_r)), '3': nu}, 'attrs': rows, 'del_ids': [], 'main': '', 'extra': []}
for pid, starts in UKONLY.items():
    c = P[pid]; dr, du = html.unescape(c['desc']['2']), html.unescape(c['desc']['3'])
    U = units(du); rm_u = [b[0] for b in U if any((b[1] + ': ' + b[2]).startswith(s) for s in starts)]
    C[pid] = {'desc': {'2': dr, '3': tidy(remove(du, rm_u))}, 'attrs': [], 'del_ids': [], 'main': '', 'extra': []}
for pid, (rows, sr, su) in SECT.items():
    c = P[pid]; dr, du = html.unescape(c['desc']['2']), html.unescape(c['desc']['3'])
    nr, nu = re.sub(sr[0], sr[1], dr, count=1, flags=re.S), re.sub(su[0], su[1], du, count=1, flags=re.S)
    if nr == dr or nu == du: raise SystemExit(pid + ': section block not found')
    C[pid] = {'desc': {'2': nr.strip(), '3': nu.strip()}, 'attrs': rows, 'del_ids': [], 'main': '', 'extra': []}
for pid, names in DELN.items():
    C[pid]['del_ids'] = [a[0] for a in P[pid]['attrs'] if a[1] in names]
    if len(C[pid]['del_ids']) != len(names): raise SystemExit(pid + ': attribute to delete not found')
for pid, c in C.items():   # no line went unremoved: the text must change
    if html.unescape(P[pid]['desc']['2']) == c['desc']['2'] and html.unescape(P[pid]['desc']['3']) == c['desc']['3']: raise SystemExit(pid + ': text unchanged')
os.makedirs(OUT, exist_ok=True); json.dump(C, open(os.path.join(OUT, 'content.json'), 'w'), ensure_ascii=False, indent=1); print(len(C), 'cards')
