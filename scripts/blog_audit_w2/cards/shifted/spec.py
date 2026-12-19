#!/usr/bin/env python3
"""spec.py [out.json] -> per-product attribute fixes for the 14 cards with shifted UK attributes (2026-12-19).
Each entry: (attribute_id, ru, uk). ru=None keeps the RU text; (a, 'DEL') deletes the attribute in both languages.
Out-of-stock cards (step 1): UK rebuilt from RU, RU only normalised (units, separators) or fixed where it is
obviously another field / contradicts the product name. In-stock cards (step 2, spec_instock.py): checked against maker data in ds/."""
import json, sys
S = {}
# ---------- step 1: out of stock ----------
S[869216] = [  # Rigol DG1022
    (15, None, '256 по горизонталі × 64 по вертикалі'),
    (23, None, 'від 100 до 240 В змінного струму RMS, від 45 до 440 Гц, категорія безпеки CAT II, менше 40 вольт-ампер'),
    (82, 'DEL'),  # RU holds pulse period/width data, not bandwidth
    (83, None, '<20 нс (від 10% до 90%)'),
]
S[869267] = [  # UNI-T UT18D
    (15, None, 'РК, 31 × 20 мм'),
    (23, 'батарея 1,5 В (R03) × 2', 'батарея 1,5 В (R03) × 2'),
    (26, None, 'Звуковий сигнал і світлодіодний індикатор'),
]
S[869274] = [  # UNI-T UT261B
    (23, None, 'батарея 9 В (6F22)'),
]
S[869286] = [  # Rigol DG4062
    (15, None, '7-дюймовий РК-дисплей (800 × 480)'),
    (23, None, '100 В ～ 240 В (45 Гц ～ 440 Гц), менше 50 Вт'),
    (88, None, 'USB-хост (2), USB, LAN'),
]
for pid, cur, ac_acc, r_acc, cap, psu_ru, psu_uk in [
    (869394, '400 мкА / 4000 мкА / 40 мА / 4000 мА / 10 А', '5%+5', '1,5%+5',
     '51,2 нФ / 512 нФ / 5,12 мкФ / 51,2 мкФ / 100 мкФ: ±(3%+5)',
     'блок питания 220 В, 50 Гц; батарея 7,4 В, 3600 мА·ч', 'блок живлення 220 В, 50 Гц; батарея 7,4 В, 3600 мА·год'),
    (869395, '400 мкА / 4000 мкА / 40 мА / 400 мА / 4 А', '2,5%+5', '1,2%+5',
     '51,20 нФ / 512 нФ / 5,120 мкФ / 51,20 мкФ / 100 мкФ: ±(3%+5)',
     'блок питания 100-220 В, 50/60 Гц; батарея 7,4 В, 3600 мА·ч', 'блок живлення 100-220 В, 50/60 Гц; батарея 7,4 В, 3600 мА·год')]:
    res = '400 Ом / 4 кОм / 40 кОм / 400 кОм / 4 МОм / 40 МОм: ±(' + r_acc + ')'
    S[pid] = [  # UNI-T UTD1025CL / UTD1025DL (oscilloscope + multimeter)
        (12, None, '400 мВ / 4 В / 40 В / 400 В: ±(1%+5)'),
        (13, None, '400 мВ / 4 В / 40 В / 400 В: ±(1,2%+5)'),
        (16, cur + ': ±(1,5%+5)', cur + ': ±(1,5%+5)'),
        (17, cur + ': ±(' + ac_acc + ')', cur + ': ±(' + ac_acc + ')'),
        (18, res, res),
        (19, cap, cap),
        (152, 'Осциллографы', 'Осцилографи'),
        (15, '3,5 дюйма', '3,5 дюйма'),
        (23, psu_ru, psu_uk),
    ]
S[869394] += [(347, None, '25 МГц')]
S[869395] += [(379, 'Edge, Pulse, Video, Slope', 'Edge, Pulse, Video, Slope'), (82, None, '25 МГц')]
S[869454] = [  # UNI-T UT216D
    (12, None, '600 мВ / 6 В / 60 В / 600 В / 1000 В'),
    (13, None, '6 В / 60 В / 600 В / 750 В'),
    (18, '600 Ом / 6 кОм / 60 кОм / 600 кОм / 6 МОм / 60 МОм', '600 Ом / 6 кОм / 60 кОм / 600 кОм / 6 МОм / 60 МОм'),
    (20, None, '10 Гц - 1 МГц'),
    (19, None, '60 нФ / 600 нФ / 6 мкФ / 60 мкФ / 600 мкФ / 6 мФ / 60 мФ'),
    (22, None, '-40 °C ～ 1000 °C (-40 °F ～ 1832 °F)'),
    (152, 'Токоизмерительные клещи', 'Струмовимірювальні кліщі'),
    (158, None, '24 місяці'),
    (15, None, 'OLED, макс. 6000 одиниць, 38 × 24 мм'),
    (23, 'батарея 3 × AAA 1,5 В', 'батарея 3 × AAA 1,5 В'),
    (271, 'Измерение тока и напряжения', 'Вимірювання струму і напруги'),
    (36, None, 'Автоматичний'),
]
# ---------- step 2: in stock ----------
try:
    from spec_instock import S2
    S.update(S2)
except ImportError:
    print('no spec_instock.py yet', file=sys.stderr)

bad = ''.join(chr(c) for c in (0xab, 0xbb, 0x2013, 0x2014, 0x201c, 0x201d, 0x2026))
out = []
for pid, rows in S.items():
    seen = set()
    for row in rows:
        a = row[0]
        assert a not in seen, (pid, a); seen.add(a)
        if row[1] == 'DEL':
            out.append({'p': pid, 'a': a, 'del': 1}); continue
        ru, uk = row[1], row[2]
        for t in (ru or '', uk):
            assert not any(c in bad for c in t), (pid, a, t)
        out.append({'p': pid, 'a': a, 'ru': ru, 'uk': uk})
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else 'spec.json', 'w'), ensure_ascii=False, indent=0)
print(len(S), 'products,', len(out), 'rows')
