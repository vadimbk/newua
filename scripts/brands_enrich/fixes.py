#!/usr/bin/env python3
"""fixes.py <run dir>: hand corrections after build.py (my review of the answers), applied to <run>/content.json in place.
drop: RU attribute names to leave out of the added rows; set: rows to add or overwrite; dels: attribute ids to delete;
no_desc: keep the current text (the answer text is rejected)."""
import json, os, sys
run = sys.argv[1]
C = json.load(open(run + '/content.json'))
D = json.load(open('/var/www/ls.radio-shop.com.ua/save/brands_20261222/dump_before.json'))
R300 = ['7806528', '7806529', '7806530', '7806531', '7806532', '7806533', '7806534']
FIX1 = {
    # useless rows: the model is already in the name
    '7806410': {'drop': ['Модель']}, '7810652': {'drop': ['Модель']},
    # viscosity without a unit is no fact
    '7810617': {'drop': ['Вязкость']}, '7810626': {'drop': ['Вязкость']}, '7810625': {'drop': ['Вязкость']},
    '7810614': {'drop': ['Вязкость'], 'no_desc': True}, '7810615': {'drop': ['Вязкость'], 'no_desc': True},
    # 10 ml is the syringe of another variant of the family page
    '7806516': {'drop': ['Объем, мл']},
    # our card is the 220 V version
    '7806429': {'set': [['Частота сети, Гц', 'Частота мережі, Гц', '50', '50']], 'drop': ['Частота сети, Гц']},
    # "110-220" is a voltage, not an airflow
    '7794248': {'drop': ['Воздушный поток, л/мин']},
    # an own 664 row would hide the rare rows that the writer folds into 664
    '7796918': {'drop': ['Дополнительные характеристики'], 'set': [['Количество насадок в комплекте', 'Кількість насадок у комплекті', '20 шт', '20 шт']]},
    # 305D-IV: the names that the category already uses
    '904228': {'drop': ['Выходной ток, А', 'Выходное напряжение', 'Входное напряжение', 'Тип выходных разъёмов'],
               'set': [['Выходной ток', 'Вихідний струм', '0-5 А', '0-5 А'], ['Выходное напряжение', 'Вихідна напруга', '0-30 В', '0-30 В'],
                       ['Питание', 'Живлення', '220 В', '220 В'], ['Тип выходных разъёмов', 'Тип вихідних роз\'ємів', 'гнёзда банан 4 мм', 'гнізда банан 4 мм']]},
    # R300 3.5 mm: width was 3,0 (name, page and the old diameter row say 3,5)
    '7806533': {'set': [['Ширина ленты, мм', 'Ширина стрічки, мм', '3,5', '3,5']]},
}
FIX2 = {
    '902241': {'set': [['Постоянное напряжение (DC)', 'Постійна напруга (DC)', '0-30В', '0-30В'], ['Постоянный ток (DC)', 'Постійний струм (DC)', '0-10А', '0-10А']]},
    '7794016': {'set': [['Тип разъема', "Тип роз'єму", 'MR60 (штекер)', 'MR60 (штекер)']]},
    '902251': {'set': [['Полоса пропускания', 'Смуга пропуску', '100 МГц', '100 МГц']]},
    '902252': {'set': [['Полоса пропускания', 'Смуга пропуску', '100 МГц', '100 МГц']]},
}
for pid in ('7816216', '7816217', '7816218'):  # WAGO 222: 0,08 mm2, not 0,8
    FIX2[pid] = {'set': [['Сечение проводов для подключения', 'Переріз проводів для підключення', '0,08-2,5 мм2; 0,08-4 мм2', '0,08-2,5 мм2; 0,08-4 мм2']]}
import re as _re
for pid, c in D.items():  # iTough X wire: the diameter row was 10 times the name
    if 'iTough X' in c['name']:
        m = _re.search(r'(\d+,\d+)\s*мм', c['name'])
        FIX2[pid] = {'set': [['Диаметр, мм', 'Діаметр, мм', m.group(1), m.group(1)]]}
FIX = FIX1 if run.rstrip('/').endswith('c1') else FIX2
ROUND2 = os.path.basename(run.rstrip('/')) in ('c3', 'c4')
if ROUND2:
    FIX = {}
# one name and one spelling per parameter across the agents' answers (second batch)
NAME2 = {'Класс защиты': ('Степень защиты', 'Ступінь захисту'), 'Класс горючести': ('Огнестойкость', 'Вогнестійкість'),
         'Пенетрация конусом': ('Пенетрация', 'Пенетрація'),
         'Кратковременная стойкость к температуре': ('Кратковременная термостойкость', 'Короткочасна термостійкість'),
         'Выдерживаемое напряжение': ('Пробивное напряжение', 'Пробивна напруга'), 'Сертификация': ('Сертификаты', 'Сертифікати'),
         'Размер монтажного отверстия': ('Монтажное отверстие', 'Монтажний отвір')}
VAL2 = {('≥2000 МОм', '≥2000 МОм'): ('≥ 2000 МОм', '≥ 2000 МОм'), ('Нейлон 66', 'Нейлон 66'): ('нейлон 66', 'нейлон 66'),
        ('1500В переменного тока, 1 мин', '1500В змінного струму, 1 хв'): ('1500 В переменного тока, 1 мин', '1500 В змінного струму, 1 хв'),
        ('1500В переменного тока за 1 мин', '1500В змінного струму за 1 хв'): ('1500 В переменного тока, 1 мин', '1500 В змінного струму, 1 хв'),
        ('1500В переменного тока', '1500В змінного струму'): ('1500 В переменного тока, 1 мин', '1500 В змінного струму, 1 хв'),
        ('500В переменного тока за 1 мин', '500В змінного струму за 1 хв'): ('500 В переменного тока, 1 мин', '500 В змінного струму, 1 хв'),
        ('100 000 циклов', '100 000 циклів'): ('≥100 000 циклов', '≥100 000 циклів'),
        ('≥ 100 000 циклов', '≥ 100 000 циклів'): ('≥100 000 циклов', '≥100 000 циклів'),
        ('не меньше 100 мОм (500В)', 'не менше 100 мОм (500В)'): ('не меньше 100 МОм (500 В)', 'не менше 100 МОм (500 В)'),
        ('500В 100 мОм min', '500В 100 мОм min'): ('не меньше 100 МОм (500 В)', 'не менше 100 МОм (500 В)')}
if FIX is FIX2:
    for pid, c in C.items():
        rows = []
        for a in c['attrs']:
            if a[0] == 'Цвет корпуса' and 'Daier' in D[pid]['name']:
                continue  # the frame colour reads as a contradiction of the colour in the name
            if a[0] in NAME2:
                a = list(NAME2[a[0]]) + a[2:]
            if (a[2], a[3]) in VAL2:
                a = a[:2] + list(VAL2[(a[2], a[3])])
            rows.append(a)
        c['attrs'] = rows
# round 2 (c3, c4): the names the DB already uses after round 1 and one spelling of the values
NAME3 = {'Электрическая прочность': ('Электрическая прочность диэлектрика', 'Електрична міцність діелектрика'),
         'Электрическая прочность изоляции': ('Электрическая прочность диэлектрика', 'Електрична міцність діелектрика'),
         'Контактная конфигурация': ('Конфигурация контактов', 'Конфігурація контактів'),
         'Длина рычага': ('Длина рычага, мм', 'Довжина важеля, мм')}
DROP3 = {('Тип', 'KW'), ('Длина рычага, мм', '0'), ('Сопротивление изоляции', 'высокое')}


def val3(name, v):
    if name == 'Электрическая прочность диэлектрика':
        m = re.fullmatch(r'(≥\s*)?(\d+)\s*В(?:\s*AC|\s*переменного тока|\s*змінного струму)?,?\s*(?:за\s*)?1\s*(?:минута|мин|хв(?:илина)?)', v)
        if m:
            return '%s%s В %s, 1 %s' % ('≥' if m.group(1) else '', m.group(2), 'переменного тока' if re.search('[ыи]', v) or 'AC' in v else '', 'мин')
    if name == 'Сопротивление изоляции':
        v = re.sub(r'(?<=\d)\s*мОм', ' МОм', v)                      # insulation in milliohm is the source's unit typo
        m = re.fullmatch(r'(?:не меньше|не менше|≥)\s*(\d+) МОм \((\d+)\s*В\)|(\d+)\s*В (\d+) МОм(?: min)?', v)
        if m:
            return '≥%s МОм (%s В)' % ((m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3)))
    if name == 'Длина рычага, мм':
        return re.sub(r'\s*мм$', '', v)
    return v


if ROUND2:
    import re
    for pid, c in C.items():
        rows = []
        for a in c['attrs']:
            a = list(a)
            if a[0] in NAME3:
                a = list(NAME3[a[0]]) + a[2:]
            ru, uk = val3(a[0], a[2]), a[3]
            if a[0] in ('Электрическая прочность диэлектрика', 'Сопротивление изоляции', 'Длина рычага, мм') and ru != a[2]:
                uk = ru.replace('переменного тока', 'змінного струму').replace(' мин', ' хв')   # the UK value is built from the RU one
            a[2], a[3] = ru, uk
            if (a[0], a[2]) in DROP3:
                continue
            rows.append(a)
        c['attrs'] = rows
if ROUND2:
    PACK = re.compile(r'(<h2>(?:Упаковка|Пакування)</h2>\s*<p>)(.*?)(</p>)', re.S)

    def pack_dedup(m):                                  # "Количество в упаковке: 10000. Количество в упаковке: 10000 шт."
        seen, keep = [], []
        for x in [y.strip() for y in re.split(r'(?<=\.)\s+', m.group(2)) if y.strip()]:
            k = (re.sub(r'[^\w]+|шт', '', x.split(':')[0].lower()), tuple(re.findall(r'\d+', x)))
            if k in seen: continue
            seen.append(k); keep.append(x)
        return m.group(1) + ' '.join(keep) + m.group(3)
    DESC3 = {'898187': [('\n<h2>Упаковка</h2>\n<p>Упаковка: 50шт.</p>', ''), ('\n<h2>Пакування</h2>\n<p>Упаковка: 50шт.</p>', '')],   # carton of 50, not a 1 g syringe
             '7793950': [('Термпопара', 'Термопара')]}
    for pid, c in C.items():
        for l in ('2', '3'):
            if c.get('desc', {}).get(l):
                t = PACK.sub(pack_dedup, c['desc'][l])
                for a, b in DESC3.get(pid, []):
                    t = t.replace(a, b)
                c['desc'][l] = t
# c4 (YIHUA factory site): the page is another product or another revision than the card
DROP4 = {'898321': 'page of the 930-III kit with preheater specs', '895796': 'RCS201158 is the diaphragm-pump 852, the page the brushless one',
         '902013': 'US 110 V page of the 959D', '7806550': 'page power/vacuum of another 948 revision (90 W, 0.05 MPa)'}
if os.path.basename(run.rstrip('/')) == 'c4':
    for pid in DROP4:
        C.pop(pid, None)
    # 813: the agent's own extra row holds functions (shop rule: functions go to the text as a list), and it would hide the rare rows
    import html as _h
    J4 = json.load(open(run + '/jobs.json'))
    for pid in ('7793981',):
        c = C.get(pid)
        row = next((a for a in c['attrs'] if a[0] == 'Дополнительные характеристики'), None) if c else None
        if row:
            c['attrs'] = [a for a in c['attrs'] if a is not row]
            c.setdefault('desc', {})
            for l, k, i, hd in (('2', 'cur_text_ru', 2, 'Дополнительные функции'), ('3', 'cur_text_uk', 3, 'Додаткові функції')):
                base = c['desc'].get(l) or _h.unescape(J4[pid][k])
                items = ''.join('<li>%s</li>' % (x.strip()[:1].upper() + x.strip()[1:]) for x in row[i].split(';') if x.strip())
                c['desc'][l] = base.rstrip() + '\n<h2>%s</h2>\n<ul>%s</ul>' % (hd, items)
n = 0
for pid in (R300 if FIX is FIX1 else []):  # a wick has a width, not a diameter: the duplicate "Диаметр, мм" row goes on every R300 card
    have = {a[0] for a in D[pid]['attrs']}
    if 1840 in have and 1615 in have:
        FIX.setdefault(pid, {}).setdefault('dels', []).append(1840)
for pid, f in FIX.items():
    c = C.setdefault(pid, {'attrs': [], 'del_ids': [], 'main': '', 'extra': []})
    if f.get('drop'):
        c['attrs'] = [a for a in c['attrs'] if a[0] not in f['drop']]
    for r in f.get('set', []):
        c['attrs'] = [a for a in c['attrs'] if a[0] != r[0]] + [r]
    for i in f.get('dels', []):
        if i not in c['del_ids']:
            c['del_ids'].append(i)
    if f.get('no_desc'):
        c.pop('desc', None)
    n += 1
if FIX is FIX1:
    C.pop('902013', None)  # the page is a newer revision of 959D than ours
for pid in [p for p, c in C.items() if not (c['attrs'] or c['del_ids'] or c['extra'] or c.get('desc'))]:
    del C[pid]
json.dump(C, open(run + '/content.json', 'w'), ensure_ascii=False, indent=1)
print('fixed', n, 'cards; content', len(C))
