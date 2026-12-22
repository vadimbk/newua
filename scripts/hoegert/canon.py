"""Attribute names as the site has them (shared by build.py and content.py): exact name after ё/² folding, a name without its unit
that exists with one, and synonyms of existing attributes found in the 2026-12-22 run."""
import re
SYN = {'Сопротивление проколу': 'Стойкость к проколу', 'Стандарты': 'Стандарт', 'Светоотражающие полосы': 'Светоотражающие элементы',
       'Светоотражающие ленты': 'Светоотражающие элементы', 'Наличие крючка': 'Крючок'}
key = lambda s: re.sub(r'[\W_]+', '', s.lower().replace('\u0451', '\u0435'))
norm = lambda n: key(n.replace('\u00b2', '2').replace('\u00b3', '3'))
base = lambda n: norm(re.sub(r',[^,]*$', '', n))


def load(path):
    C, B, n, nb = {}, {}, {}, {}
    for l in open(path, encoding='utf-8'):
        x = l.rstrip('\n').split('\t')
        if len(x) != 3: continue
        u = int(x[2])
        if u > n.get(norm(x[0]), -1): C[norm(x[0])] = (x[0], x[1]); n[norm(x[0])] = u
        if ',' in x[0] and u > nb.get(base(x[0]), 0): B[base(x[0])] = (x[0], x[1]); nb[base(x[0])] = u
    return C, B


def canon(C, B, ru, uk, value):
    """existing (RU, UK) pair for a name, or None"""
    ru = SYN.get(ru, ru)
    if norm(ru) in C: return C[norm(ru)]
    if ',' not in ru and base(ru) in B and re.fullmatch(r'[\d\s.,x\u00d7/+-]+', value or ''): return B[base(ru)]   # "Количество проволок" = "..., шт"
    return None
