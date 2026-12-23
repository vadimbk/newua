#!/usr/bin/env python3
"""fix_answers.py <run dir>: my hand edits of the agents' texts and kits -> <run>/bz/answers.json (read last by build.py).
cut: [(RU text, UK text)] removed from text_ru / text_uk; sub: [(lang, old, new)]; empty: fields to clear.
Single-item kits (the product itself) are cleared by build.py."""
import json, glob, os, sys, re
run = sys.argv[1]
A = {}
for f in sorted(glob.glob(run + '/b[0-9]*/answers.json')):
    A.update(json.load(open(f)))
NS_P = ('Белую внутреннюю пробку', 'Білу внутрішню пробку')
E1 = {
    '7810634': {'cutp': NS_P}, '7810636': {'cutp': NS_P}, '7810635': {'cutp': NS_P}, '7810632': {'cutp': NS_P},
    '7810633': {'cutp': NS_P, 'cut': [(' Паста даёт хороший результат при пайке.', ' Паста дає гарний результат при паянні.')]},
    '7806516': {'empty': ['text_ru', 'text_uk']},
    '7810614': {'empty': ['text_ru', 'text_uk']}, '7810615': {'empty': ['text_ru', 'text_uk']},
    '7810637': {'cut': [(' Паста не содержит примесей и хорошо подходит для точной работы.', ' Паста не містить домішок і добре підходить для точної роботи.')]},
    '901783': {'cut': [(' Паста поставляется в шприце-тюбике.', ' Паста постачається в шприці-тюбику.'),
                       (' Температура плавления флюса немного выше, чем у оловянного припоя.', " Температура плавлення флюсу трохи вища, ніж в олов'яного припою.")]},
    '7806522': {'sub': [('text_ru', 'Mechanic в шприце', 'Mechanic SD360 в шприце'), ('text_uk', 'Mechanic у шприці', 'Mechanic SD360 у шприці')]},
    '869600': {'empty': ['text_ru', 'text_uk']},
    '7793024': {'empty': ['kit_ru', 'kit_uk']}, '7790439': {'empty': ['kit_ru', 'kit_uk']},
    '902006': {'sub': [('text_ru', ' профессионального уровня', ''), ('text_uk', ' професійного рівня', '')]},
}
E2 = {
    '7807495': {'drop_attr': ['Размер кончика, мм']}, '7807494': {'drop_attr': ['Размер кончика, мм']},
    # 3005D: the detector rows belong to another device; the voltage step of the old 664 row gets its own row
    '895823': {'drop_attr': ['Диапазон частот детектора радиосигнала', 'Уровень сигнала детектора'],
               'add_attr': [['Шаг регулировки напряжения', 'Крок регулювання напруги', '100 мВ', '100 мВ']],
               'empty': ['text_ru', 'text_uk']},  # its text repeats the detector and a comparison with other supplies
    '898053': {'add_attr': [['Размеры коврика', 'Розміри килимка', '35,8 x 26 x 0,5 см', '35,8 x 26 x 0,5 см']]},
    '900672': {'set_attr': [['Шумы и пульсации', 'Шуми та пульсації', 'CV = 1 mVrms / CC = 3 mArms (20 Гц - 20 МГц)', 'CV = 1 mVrms / CC = 3 mArms (20 Гц - 20 МГц)']]},
    '902248': {'undel': [9154]},
    '901700': {'set_attr': [['Рабочая температура °C', 'Робоча температура °C', '-60...+250 °C', '-60...+250 °C']]},
    '901701': {'set_attr': [['Рабочая температура °C', 'Робоча температура °C', '-60...+250 °C', '-60...+250 °C']]},
    # the generator is a feature of VDS6102A, not of VDS6102
    '902251': {'cut': [(' В приборе есть встроенный генератор сигналов, позволяющий формировать и снимать сигналы одним устройством.',
                        ' У приладі є вбудований генератор сигналів, що дає змогу формувати та знімати сигнали одним пристроєм.')],
               'empty': ['kit_ru', 'kit_uk']},
    '898188': {'sub': [('text_ru', 'Паста стойка к', 'Паста стойкая к')]},
}
# the probe count of these kits is a guess of the agent (the page gives none): no kit
for _p in ('898290', '898293', '898289', '902254', '898301', '898300', '902252', '7793966', '902247', '902248', '902249'):
    E2.setdefault(_p, {}).setdefault('empty', []).extend(['kit_ru', 'kit_uk'])
# round 2 (c3: Daier, Mechanic, small brands from maker sites and dealers, 2026-12-22 night)
E3 = {
    # the agent split the card's own extra row; the 25 C of the viscosity goes into the value, not the name
    '7806525': {'drop_attr': ['Вязкость (при 25 °C)'], 'add_attr': [['Вязкость', "В'язкість", '200 Па*с при 25 °C', '200 Па*с при 25 °C']]},
    '898187': {'drop_attr': ['Пенетрация (консистенция), 1/10 мм']},   # 320 is not on the HY880 1 g page
}
E4 = {}   # c4: YIHUA factory site
E = {'c1': E1, 'c2': E2, 'c3': E3, 'c4': E4}[os.path.basename(run.rstrip('/'))]
out = {}
for pid, e in E.items():
    a = json.loads(json.dumps(A[pid]))
    for ru, uk in e.get('cut', []):
        assert ru in a['text_ru'] and uk in a['text_uk'], (pid, ru)
        a['text_ru'] = a['text_ru'].replace(ru, ''); a['text_uk'] = a['text_uk'].replace(uk, '')
    if e.get('cutp'):
        for k, w in (('text_ru', e['cutp'][0]), ('text_uk', e['cutp'][1])):
            n = len(a[k]); a[k] = re.sub(r'<p>[^<]*%s[^<]*</p>' % re.escape(w), '', a[k]); assert len(a[k]) < n, (pid, k)
    for k, old, new in e.get('sub', []):
        assert old in a[k], (pid, k, old)
        a[k] = a[k].replace(old, new)
    a['attrs'] = [x for x in a['attrs'] if x[0] not in e.get('drop_attr', [])] + e.get('add_attr', [])
    for r in e.get('set_attr', []):
        a['attrs'] = [x for x in a['attrs'] if x[0] != r[0]] + [r]
    a['del_ids'] = [i for i in a['del_ids'] if int(i) not in e.get('undel', [])]
    for k in e.get('empty', []):
        a[k] = [] if k.startswith('kit') else ''
    out[pid] = a
os.makedirs(run + '/bz', exist_ok=True)
json.dump(out, open(run + '/bz/answers.json', 'w'), ensure_ascii=False, indent=1)
print('edited', len(out))
