"""newlib.py: texts of the NEW VIROK cards (n_*.py, written from new_facts.json, 2026-12-22).
card(code, name_ru, name_uk, attrs, texts): attrs = [(RU attribute name, ru value[, uk value])], uk value = ru value when omitted;
texts = [R1, R2, U1, U2]: two paragraphs RU, the same two in UK. Kit: attribute 'Комплектация' (items divided by '; '),
purpose: attribute 'Назначение' (a sentence); kit_purpose.finish() moves both into the text under their subheadings.
NEWNAME[RU attribute name] = UK name, for a name the DB does not have yet (rare names go to 'Дополнительные характеристики')."""
C = {}; NEWNAME = {}
def card(code, name_ru, name_uk, attrs, t):
    a = []
    for x in attrs:
        if x is None: continue
        n, r = x[0], x[1]; u = x[2] if len(x) > 2 else r
        if r: a.append([n, r, u])
    assert code not in C, code; assert len(t) == 4, code
    C[code] = {'n': [' '.join(name_ru.split()), ' '.join(name_uk.split())], 'a': a, 't': [' '.join(s.split()) for s in t]}
YES = ('есть', 'є'); NO = ('нет', 'немає')
