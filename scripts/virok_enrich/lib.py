"""lib.py: helpers of the VIROK texts: C[code] = {'a': [[RU name, ru, uk]], 't': [R1, R2, U1, U2]}. Texts and facts were written by hand from facts.json (2026-12-21)."""
C = {}
def card(code, attrs, t):
    a = []
    for x in attrs:
        if x is None: continue
        n, r = x[0], x[1]; u = x[2] if len(x) > 2 else r
        if r: a.append([n, r, u])
    assert code not in C, code; assert len(t) == 4, code; C[code] = {'a': a, 't': [' '.join(s.split()) for s in t]}
YES = ('есть', 'є'); NO = ('нет', 'немає')
