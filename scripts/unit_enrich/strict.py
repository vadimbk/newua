#!/usr/bin/env python3
"""strict.py <dir> <cards.json>: rows of the maker that no single attribute holds. A row counts as present only when one attribute
(or one item of the common attribute) has its numbers AND its name fits (mapped id, or a common stem with the RU name)."""
import json, re, sys, html, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
def load(D):
    TM = {}
    for fn in (f'{D}/tm.tsv', f'{HERE}/tm_fix.tsv', f'{HERE}/param_names.tsv'):
        if os.path.exists(fn):
            for l in open(fn):
                c = l.rstrip('\n').split('\t')
                if len(c) == 4: TM[(c[0], c[1])] = (c[2], c[3])
    MAP = []
    for l in open(f'{HERE}/attr_map.tsv'):
        if l.startswith('#') or not l.strip(): continue
        a = l.rstrip('\n').split('\t'); MAP.append((re.compile(a[0]), a[1], a[2]))
    return TM, MAP
def nums(s):
    s = re.sub(r'(?<=\d),(?=\d)', '.', s); s = re.sub(r'(?<=\d)[ \u00a0](?=\d{3}(?!\d))', '', s); return [float(x) for x in re.findall(r'\d+(?:\.\d+)?', s)]
def ennums(s): return [float(x) for x in re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d{3}\b)', '', s))]
def near(x, on): return any(abs(x * k - y) <= 2e-3 * max(abs(y), 1e-9) for k in (1, 1000, .001, 1e6, 1e-6, 10, .1) for y in on)
STOP2 = {'колич', 'кільк', 'вимір', 'діапа', 'прила', 'індик', 'также', 'також', 'более', 'менее', 'понад', 'менше', 'около', 'близь', 'цифро', 'макси', 'мінім', 'миним', 'встро', 'вбудо', 'издел', 'вироб', 'данны', 'даних', 'показ', 'нетто', 'автом'}
STOP = {'измер', 'диапа', 'значе', 'режим', 'функц', 'прибо', 'индик'}
SYN = {'пиксе': 'камер', 'піксе': 'камер', 'диспл': 'экран', 'екран': 'экран', 'жкдис': 'экран', 'памят': 'хране', 'пам': 'хране', 'запис': 'хране', 'зберіг': 'хране', 'збере': 'хране', 'губок': 'обхва', 'раскр': 'обхва', 'розкр': 'обхва', 'захва': 'обхва', 'захоп': 'обхва', 'охват': 'обхва', 'обхво': 'обхва', 'масса': 'вес', 'маса': 'вес', 'вага': 'вес',
 'питан': 'питан', 'живле': 'питан', 'батар': 'питан', 'элеме': 'питан', 'акуму': 'питан', 'аккум': 'питан', 'точно': 'погре', 'похиб': 'погре', 'разре': 'дискр', 'розді': 'дискр', 'разме': 'габар', 'розмі': 'габар', 'пылев': 'степе', 'автов': 'автоо', 'вимкн': 'отклю', 'выклю': 'отклю', 'отклю': 'отклю', 'заряд': 'заряд', 'дальн': 'расст', 'утрим': 'удерж', 'фикса': 'удерж', 'фікса': 'удерж', 'звуко': 'звуко', 'зумме': 'звуко', 'зумер': 'звуко', 'прозв': 'прозв', 'продз': 'прозв', 'цілос': 'прозв', 'целос': 'прозв', 'подсв': 'подсв', 'підсв': 'подсв'}
def stems(s):
    s = re.sub(r"['\u2019]", '', re.sub(r'\([A-Za-z /]+\)', ' ', s.lower().replace('ё', 'е')))
    return {SYN.get(w[:5], w[:5]) for w in re.findall(r'[а-яіїєґa-z]{3,}', s) if len(w) > 3 or w in ('вес', 'ток')} - STOP - STOP2
def items(a):
    o = []
    for i, v in (a or {}).items():
        if '2' not in v: continue
        n, t = v['2'][0].strip(), v['2'][1]
        if n in ('Дополнительные характеристики', 'Особенности', 'Дополнительные функции'):
            for z in re.split(r'; (?=[А-ЯA-Z][^:;]{2,60}: )', t): k, _, w = z.partition(': '); o.append((i, k, w or k))
        else: o.append((i, n, t))
    return o
def covered(x, y, it, TM, MAP):
    q = [z for z in ennums(y) if z]; ids = next((i.split(',') for r, i, m in MAP if r.search(x.lower())), []); ru = TM.get(('p', x), ('',))[0]; st = stems(ru)
    for i, n, t in it:
        fit = i in ids or (st & stems(n)) or any(z.startswith('NEW:') and z[4:].split('|')[0] == n for z in ids)
        if not q:
            if fit and y != '+' or fit: return True
            continue
        on = nums(t + ' ' + n)
        if fit and all(near(z, on) for z in q): return True
        if len(q) >= 3 and sum(near(z, on) for z in q) == len(q): return True
    return False
if __name__ == '__main__':
    D, CF = sys.argv[1:3]; F = json.load(open(f'{D}/facts.json')); C = json.load(open(CF)); TM, MAP = load(D); R = {}; P = collections.Counter(); n = collections.Counter()
    for p, f in F.items():
        it = items(C[p]['a'])
        for x, y in f['rows']:
            if '\u00b0F' in y and '\u00b0C' not in y or re.search('accessor|\u00b0F', x, re.I): continue
            n['rows'] += 1
            if not covered(x, y, it, TM, MAP): R.setdefault(p, []).append([x, y]); P[(x, y == '+')] += 1; n['missing +' if y == '+' else 'missing value'] += 1
    json.dump(R, open(f'{D}/strict.json', 'w'), ensure_ascii=False); print(dict(n), 'cards', len(R), 'names', len(P), sum(1 for x in P if not x[1]))
    open(f'{D}/strict_names.tsv', 'w').write(''.join(f'{k}\t{"+" if a else ""}\t{x}\n' for (x, a), k in P.most_common()))
