#!/usr/bin/env python3
"""vals.py - values of the maker's table (Polish) -> RU / UK. Numbers and units by rules, words by the dictionary val_tr.tsv (PL, RU, UK).
conv(value) -> (ru, uk, [words without a translation]). Run as a script: vals.py <work dir> -> words_todo.tsv, count of the untranslated words."""
import collections, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
D = {}; DA = {}; AT = ['']  # DA: (attribute, word), AT: attribute of the value in work
dec = lambda t: re.sub(r'(?<![A-Za-z\d.-])(\d+)\.(\d+)(?![\d.]|[A-Z])', r'\1,\2', re.sub(r'(?<=\dx)(\d+)\.(\d+)', r'\1,\2', t))
uk = lambda t: re.sub(r'(ксу|тру|зу|пу|ту|ву|лу|ру)юч(ий|а|е|і|ого|ої|их|им|ою)\b', lambda m: m.group(1) + 'вальн' + m.group(2), t)  # "фіксуючий" -> "фіксувальний"
nz = lambda t: re.sub('нержавков?(ої|ій|а|их)\\b', lambda m: 'нержавіюч' + m.group(1) if m.group(1) != 'а' else 'нержавіюча сталь', t.replace('нержавку', 'нержавіючу сталь'))
for f in ('val_tr.tsv', 'val_fix.tsv'):
    if os.path.exists(H + '/' + f):
        for l in open(H + '/' + f, encoding='utf-8'):
            a = l.rstrip('\n').split('\t')
            if len(a) < 3 or a[0][:1] == '#' or re.fullmatch('[A-Za-z]{1,2}', a[0]): continue  # one letter = a size of clothes
            t = (dec(a[1]).rstrip(', ') if a[0][-1:] == ',' else dec(a[1]), nz(uk(dec(a[2]).rstrip(', ') if a[0][-1:] == ',' else dec(a[2])))); k = a[0].lower().rstrip(', ')
            if len(a) > 3: DA[(a[3], k)] = t
            else: D[k] = t
def split(v, sep=','):
    """at commas outside of brackets"""
    o, d, b = [], 0, ''
    for i, c in enumerate(v):
        d += (c == '(') - (c == ')' and d > 0)
        if c == sep and d == 0 and v[i + 1:i + 2] in (' ', ''): o.append(b); b = ''
        else: b += c
    return [x.strip() for x in o + [b] if x.strip()]
# unit: Polish spelling, RU, UK
U = [x.split('|') for x in '''min⁻¹|об/мин|об/хв
obr/min|об/мин|об/хв
m/s²|м/с²|м/с²
m/s2|м/с²|м/с²
l/min|л/мин|л/хв
l/h|л/ч|л/год
m³/h|м³/ч|м³/год
m³/min|м³/мин|м³/хв
m/min|м/мин|м/хв
m/s|м/с|м/с
g/m²|г/м²|г/м²
kg/h|кг/ч|кг/год
g/h|г/ч|г/год
km/h|км/ч|км/год
N/mm²|Н/мм²|Н/мм²
dB(A)|дБ(A)|дБ(A)
dB|дБ|дБ
mAh|мАч|мАг
kWh|кВт·ч|кВт·год
Wh|Вт·ч|Вт·год
Ah|Ач|Аг
kVA|кВА|кВА
kW|кВт|кВт
mW|мВт|мВт
W|Вт|Вт
kV|кВ|кВ
mV|мВ|мВ
V|В|В
mA|мА|мА
µA|мкА|мкА
A|А|А
kHz|кГц|кГц
MHz|МГц|МГц
Hz|Гц|Гц
kΩ|кОм|кОм
MΩ|МОм|МОм
Ω|Ом|Ом
µF|мкФ|мкФ
mm²|мм²|мм²
mm2|мм²|мм²
cm²|см²|см²
m²|м²|м²
cm³|см³|см³
m³|м³|м³
mm|мм|мм
cm|см|см
km|км|км
µm|мкм|мкм
nm|нм|нм
kNm|кН·м|кН·м
Nm|Нм|Нм
kN|кН|кН
N|Н|Н
MPa|МПа|МПа
kPa|кПа|кПа
hPa|гПа|гПа
Pa|Па|Па
bar|бар|бар
kg|кг|кг
mg|мг|мг
g|г|г
t|т|т
ml|мл|мл
l|л|л
lm|лм|лм
lx|лк|лк
kJ|кДж|кДж
J|Дж|Дж
szt.|шт|шт
szt|шт|шт
min.|мин|хв
min|мин|хв
ms|мс|мс
sek.|с|с
s|с|с
godz.|ч|год
h|ч|год
m|м|м
KM|л.с.|к.с.
HP|л.с.|к.с.
˚C|°C|°C
°C|°C|°C
˚|°|°
°|°|°
K|К|К'''.split('\n')]
UM = {a: (b, c) for a, b, c in U}; UR = '|'.join(re.escape(a) for a in sorted(UM, key=len, reverse=True))
N = r'(?:[<>~±≤≥+\-\u2013]\s?)?\d+(?:[.,]\d+)?'
NUM = r'%s(?:\s?(?:[-\u2013~/x×÷\u2026+±]|\.\.\.|do)\s?%s)*' % (N, N)
QTY = re.compile(r'(?<![A-Za-z0-9])(%s)\s?(%s)(?![A-Za-z²³0-9])' % (NUM, UR))
def num(s):
    s = re.sub(r'(?<=\d)\s?(?:[~÷\u2026]|\.\.\.|do)\s?(?=\d)', '-', s)
    return re.sub(r'(?<=\d)\.(?=\d)', ',', s).replace('\u2013', '-').replace('×', 'x').strip()
CODE = re.compile(r'^(?:[A-Z0-9][A-Za-z0-9./#+()"\'\-:°%≥≤<>~ ]*|\d.*)$')
PL = 'a-z\u0105\u0107\u0119\u0142\u0144\u00f3\u015b\u017a\u017c'; PLO = '[\u0105\u0107\u0119\u0142\u0144\u00f3\u015b\u017a\u017c]'
def look(k):
    k = k.lower().strip().rstrip(', '); return DA.get((AT[0], k)) or D.get(k)
SIGN = re.compile(r'\bx\d+|\b(?:L|M|G|PH|PZ|T|H|SL|Ø)\s?=?(?=\d)|(?<=\d)\s?x\s?(?=\d)|Ø')
def piece(p):
    """one comma separated piece"""
    t = look(p)
    if t: return t[0], t[1], []
    if p in UM: return UM[p][0], UM[p][1], []
    m = re.fullmatch(r'(.*?)\s*(x\s?\d+)(\s*\(.*\))?', p)  # name x5 (sizes)
    if m and m.group(1) and look(m.group(1)):
        a, b = look(m.group(1)), conv(m.group(3).strip()[1:-1]) if m.group(3) else None; f = lambda i: a[i] + ' ' + m.group(2) + (' (%s)' % b[i] if b else ''); return f(0), f(1), b[2] if b else []
    k = p.lower()
    r = QTY.sub(lambda m: '\x01%s\x02%s\x03' % (num(m.group(1)), m.group(2)), p)
    f = lambda i: re.sub('\x01(.*?)\x02(.*?)\x03', lambda m: m.group(1) + ('' if UM[m.group(2)][i] == '°' else ' ') + UM[m.group(2)][i], r)
    rest = re.sub('\x01.*?\x03', '', r); w = re.sub(r'[\d\s().,;:/x+\-\u2013~"\'%=<>±≤≥×÷°#*]+', ' ', rest).strip()
    w = re.sub(r'\s+', ' ', re.sub(r'[\d\s().,;:/+\-\u2013~"\'%=<>±≤≥×÷°#*]+', ' ', SIGN.sub(' ', rest))).strip() and w
    if not w or CODE.match(p) and not re.search('[%s]{3}' % PL, rest) and not re.search(PLO, p):
        g = (lambda s: num(s)) if '\x01' not in r and not re.search('[A-Za-z]', r) else (lambda s: s)
        c = lambda t: re.sub(r'(?<=x)(\d+)\.(\d+)', r'\1,\2', t)  # 5Gx2.5
        return c(g(f(0))), c(g(f(1))), []
    m = re.fullmatch(r'(.*?)\s*\((.*)\)\s*(.*)', p)
    if m and (m.group(1) or m.group(3)):  # word (12 mm), 12 V (word)
        o = [conv(x) if x else ('', '', []) for x in (m.group(1), m.group(2), m.group(3))]
        j = lambda i: re.sub(r'\s+', ' ', '%s (%s) %s' % (o[0][i], o[1][i], o[2][i])).strip(); return j(0), j(1), o[0][2] + o[1][2] + o[2][2]
    m = re.fullmatch(r'(\D+?)[:\s]\s*(\d.*)', p)  # word 12 mm
    if m and m.group(1).strip().lower() in D and not re.search('[%s]{3}' % PL, QTY.sub('', m.group(2))):
        a, b = D[m.group(1).strip().lower()], piece(m.group(2)); return a[0] + ' ' + b[0], a[1] + ' ' + b[1], b[2]
    m = re.fullmatch(r'(%s\s?(?:%s)?)\s+(\D+)' % (NUM, UR), p)  # 12 mm word
    if m and m.group(2).strip().lower() in D:
        a, b = piece(m.group(1)), D[m.group(2).strip().lower()]; return a[0] + ' ' + b[0], a[1] + ' ' + b[1], a[2]
    return p, p, [p]
def agree(ru, uk_, attr):
    """gender of participles: "Покрытие: хромированное", "Обработка головки: хромированная" """
    g = 0 if attr.startswith('Покрытие') else 1 if attr.startswith('Обработка') else None
    if g is None: return ru, uk_
    f = lambda t, r, e: ', '.join(re.sub(r, lambda m: m.group(1) + e[g], x) for x in t.split(', '))
    return f(ru, r'^(\w*(?:анн|енн|черн.н|йн|матов))(?:ое|ая|ый|ые)\b', ('ое', 'ая')), f(uk_, r'^(\w*(?:ан|ен|єн|йн|инн|матов))(?:е|а|ий|і)\b', ('е', 'а'))
def conv(v):
    v = re.sub(r'\s+', ' ', v).strip(); k = v.lower()
    t = look(v)
    if t: return t[0], t[1], []
    S = split(v, ';')
    if len(S) > 1: o = [conv(x) for x in S]; return '; '.join(x[0] for x in o), '; '.join(x[1] for x in o), [w for x in o for w in x[2]]
    o = [piece(x) for x in split(v)]
    return ', '.join(x[0] for x in o), ', '.join(x[1] for x in o), [w for x in o for w in x[2]]
if __name__ == '__main__':
    W = sys.argv[1]; C = collections.Counter(); S = {}; n = ok = 0; ex = collections.Counter()
    for c, o in json.load(open(W + '/toya.json')).items():
        for k, v in o['rows']:
            if k in ('Symbol', 'Kod producenta', 'Podmiot odpowiedzialny za ten produkt na terenie UE'): continue
            n += 1; r = conv(v); ok += not r[2]
            if not r[2]: ex[(v, r[0], r[1])] += 1
            for w in set(r[2]): C[w] += 1; S.setdefault(w, k)
    open(W + '/words_todo.tsv', 'w').write('\n'.join('%s\t%s\t%d' % (w, S[w], c) for w, c in C.most_common())); print('rows', n, 'ready', ok, 'words to translate', len(C), 'characters', sum(map(len, C)))
    if len(sys.argv) > 2:
        l = [x for x in ex if x[0] != x[1]]; print('\n'.join(' | '.join(x) for x in l[::max(1, len(l)//45)]))
