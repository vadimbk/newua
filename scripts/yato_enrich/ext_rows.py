#!/usr/bin/env python3
"""Rare parameters of a TOYA card: one row each in the group "Дополнительные характеристики" (Vadym 2026-12-22), never one attribute
"Дополнительные характеристики" holding "Имя: значение; Имя: значение" (what final_attrs.py wrote on 2026-12-21).

split(ru, uk) -> [[RU name, UK name, ru, uk, 'ext'], ...] or None when the two languages do not pair. Parts are cut at "; ";
a part without ": " continues the value before it ("Питание: 2x1,5 В; AAA"). Names longer than the 64 characters of
oc_attribute_description.name are shortened by SHORT (the database would cut them silently). Self-test: python3 ext_rows.py
"""
import html, re

EXT = ('Дополнительные характеристики', 'Додаткові характеристики')
# miter saws (YT-82174 and the like): "Максимальная высота x максимальная длина реза, угол поворота по горизонтали 45° / угол наклона 0°, мм"
SHORT = [(re.compile(r'^Максимальная высота x максимальная длина реза, угол поворота по горизонтали (\S+) / угол наклона (\S+), мм$'), r'Макс. высота x длина реза (поворот \1 / наклон \2), мм'),
         (re.compile(r'^Максимальна висота x максимальна довжина різу, кут повороту по горизонталі (\S+) / кут нахилу (\S+), мм$'), r'Макс. висота x довжина різу (поворот \1 / нахил \2), мм')]


def _parts(s):
    out = []
    for x in html.unescape(html.unescape(s or '')).replace('\xa0', ' ').split('; '):
        x = x.strip()
        if not x: continue
        if ': ' in x: out.append(x.split(': ', 1))
        elif out: out[-1][1] += '; ' + x
        else: return None
    return out


def short(name):
    for r, t in SHORT: name = r.sub(t, name)
    return name


def split(ru, uk):
    a, b = _parts(ru), _parts(uk)
    if not a or not b or len(a) != len(b): return None
    rows = [[short(x[0].strip()), short(y[0].strip()), x[1].strip(), y[1].strip(), 'ext'] for x, y in zip(a, b)]
    if any(not all(r[:4]) or len(r[0]) > 64 or len(r[1]) > 64 for r in rows): return None
    if len({r[0].lower() for r in rows}) != len(rows): return None
    return rows


if __name__ == '__main__':
    r = split('Мощность динамика, Вт: 3; Питание часов: 2x1,5 В; AAA; Время работы с аккумулятором 2 Ач, ч: более 20', 'Потужність динаміка, Вт: 3; Живлення годинника: 2x1,5 В; AAA; Час роботи з акумулятором 2 Ач, год: понад 20')
    assert r == [['Мощность динамика, Вт', 'Потужність динаміка, Вт', '3', '3', 'ext'], ['Питание часов', 'Живлення годинника', '2x1,5 В; AAA', '2x1,5 В; AAA', 'ext'], ['Время работы с аккумулятором 2 Ач, ч', 'Час роботи з акумулятором 2 Ач, год', 'более 20', 'понад 20', 'ext']], r
    assert split('A: 1; B: 2', 'А: 1') is None
    assert split('Максимальная высота x максимальная длина реза, угол поворота по горизонтали 45° / угол наклона 0°, мм: 90x305', 'Максимальна висота x максимальна довжина різу, кут повороту по горизонталі 45° / кут нахилу 0°, мм: 90x305')[0][:2] == ['Макс. высота x длина реза (поворот 45° / наклон 0°), мм', 'Макс. висота x довжина різу (поворот 45° / нахил 0°), мм']
    print('ok')
