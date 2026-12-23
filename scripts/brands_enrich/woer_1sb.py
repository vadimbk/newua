#!/usr/bin/env python3
"""Woer W-1SB(3X) adhesive-lined heat-shrink cards: content from the Woer SBRS-(3X)G and SBRS-(3X)H series pages.

Vadym 2026-12-22: take the data common to both series (W-1SB is the older Woer name of the adhesive-lined
3:1 family, the exact series is not proven). Common to G and H (src/woer/s_product_1002_4.html, _493.html):
size row (expanded ID min, recovered ID max), 3:1, continuous operating -45..125 C, full shrink >=125 C,
standard values tensile >=10.4 MPa, elongation >=200 %, after ageing >=100 %, dielectric >=15 kV/mm (IEC 60243),
adhesive softening point 95+-5 C (ASTM E28). Not common (left as the supplier has them when they fit both
series): wall/adhesive thickness, water absorption, halogen free (H only).
Supplier rows that contradict the maker are replaced or removed: shrink temperature +120, adhesive melting
70-90 C (below the softening point), tensile >=12, "Prochnost 12 mPa", softening 96 C ASTM E8, "thin-wall".

Usage: python3 woer_1sb.py <cards.json from woer_1sb_state.php> <out content.json>
"""
import json
import sys

SET = [
    ('Вид', 'Вид', 'двухслойная с клеем', 'двошарова з клеєм'),
    ('Температура усадки оболочки, °С', 'Температура усадки оболонки, °С', '≥125', '≥125'),
    ('Точка размягчения', "Точка розм'якнення", '95 ±5 °C (клей, ASTM E28)', '95 ±5 °C (клей, ASTM E28)'),
    ('Усилие на растяжение', 'Зусилля на розтяжіння', '≥10,4 МПа (ASTM D2671)', '≥10,4 МПа (ASTM D2671)'),
    ('Удлинение до разрыва', 'Подовження до розриву', '≥200 % (ASTM D2671)', '≥200 % (ASTM D2671)'),
    ('Удлинение до разрыва после термического износа', 'Подовження до розриву після термічного зносу',
     '≥100 % (158 °C, 168 ч)', '≥100 % (158 °C, 168 год)'),
    ('Диэлектрическая прочность', 'Діелектрична міцність', '≥15 кВ/мм (IEC 60243)', '≥15 кВ/мм (IEC 60243)'),
    ('Рабочая температура °C', 'Робоча температура °C', 'от -45 °С до +125 °С', 'від -45 °С до +125 °С'),
]
DEL = [9045, 6472]  # adhesive melting 70-90 C, "Prochnost na rastyazhenie 12 mPa"

RU = ('<p>Термоусаживаемая трубка WOER W-1SB(3X) двухслойная: наружный слой из полиолефина, внутренний слой '
      'из термоплавкого клея. Коэффициент усадки 3:1. При нагреве трубка сжимается, клей расплавляется и заполняет '
      'зазоры, поэтому место соединения защищено от воды, влаги и загрязнений.</p>'
      '<p>Внутренний диаметр трубки до усадки {d0} мм, после полной усадки не более {d1} мм. Цвет {col_ru}. '
      'Трубка полностью усаживается при температуре от 125 °C, для нагрева подходит термофен или газовая горелка. '
      'Рабочая температура от -45 до +125 °C.</p>'
      '<h2>Назначение</h2>'
      '<p>Герметичная изоляция и защита от коррозии мест соединения проводов, кабелей, клемм и металлической '
      'арматуры.</p>')
UK = ('<p>Термозбіжна трубка WOER W-1SB(3X) двошарова: зовнішній шар з поліолефіну, внутрішній шар '
      "з термоплавкого клею. Коефіцієнт усадки 3:1. Під час нагрівання трубка стискається, клей розплавляється й заповнює "
      "зазори, тому місце з'єднання захищене від води, вологи та забруднень.</p>"
      '<p>Внутрішній діаметр трубки до усадки {d0} мм, після повної усадки не більше {d1} мм. Колір {col_uk}. '
      'Трубка повністю усаджується за температури від 125 °C, для нагрівання підходить термофен або газовий пальник. '
      'Робоча температура від -45 до +125 °C.</p>'
      '<h2>Призначення</h2>'
      "<p>Герметична ізоляція та захист від корозії місць з'єднання проводів, кабелів, клем і металевої "
      'арматури.</p>')

# size rows common to SBRS-(3X)G and SBRS-(3X)H: expanded ID min -> recovered ID max
ROWS = {'2.4': '0.8', '3.2': '1.0', '4.8': '1.6', '6.4': '2.2', '7.9': '2.7', '9.5': '3.2', '12.7': '4.2',
        '15': '5.2', '19.1': '6.3', '25.4': '8.5', '30': '10.2', '39': '13.5', '50': '17', '64': '21',
        '75': '25', '90': '30', '100': '34', '125': '42'}


def num(s):
    return s.replace(',', '.').strip()


def main():
    cards = json.load(open(sys.argv[1], encoding='utf-8'))
    out = {}
    for pid, c in cards.items():
        d0, d1 = num(c['d0']), num(c['d1'])
        if ROWS.get(d0) is None or float(ROWS[d0]) != float(d1):
            raise SystemExit('%s: size %s/%s is not a row of both Woer tables' % (pid, d0, d1))
        f = {'d0': d0.replace('.', ','), 'd1': d1.replace('.', ','), 'col_ru': c['col_ru'], 'col_uk': c['col_uk']}
        attrs = [list(r) for r in SET]
        # unify the decimal comma of the size rows
        attrs.append(['Диаметр до усадки, мм', 'Діаметр до усадки, мм', f['d0'], f['d0']])
        attrs.append(['Диаметр после усадки, мм', 'Діаметр після усадки, мм', f['d1'], f['d1']])
        out[pid] = {'desc': {'2': RU.format(**f), '3': UK.format(**f)}, 'attrs': attrs, 'del_ids': DEL,
                    'main': '', 'extra': []}
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(out), 'cards')


if __name__ == '__main__':
    main()
