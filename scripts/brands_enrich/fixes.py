#!/usr/bin/env python3
"""fixes.py <run dir>: hand corrections after build.py (my review of the answers), applied to <run>/content.json in place.
drop: RU attribute names to leave out of the added rows; set: rows to add or overwrite; dels: attribute ids to delete;
no_desc: keep the current text (the answer text is rejected)."""
import json, sys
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
