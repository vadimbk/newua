#!/usr/bin/env python3
"""build_attrs.py <work dir>: facts.json + pairs.json + map.tsv + name_tr.tsv + val_tr.tsv -> attrs.json {pid: [[RU name, UK name, ru, uk]]}
and attrs_todo.tsv (names / values that still need a translation, nothing is guessed).
Rows come from the Bosch spec tables. Vibration (value + uncertainty K per mode) -> one row "Уровень вибрации" with the mode captions;
noise (pressure, power, K) -> "Уровень звукового давления" / "Уровень звуковой мощности" as "89 ± 3 дБ(A)". A name of map.tsv goes to that
shop attribute (its unit cut from the value); every other name keeps the Bosch wording of both languages."""
import collections, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip() and not l.startswith('#')] if os.path.exists(f) else []
F = json.load(open(W + '/facts.json')); P = json.load(open(W + '/pairs.json'))
U2R = {k: v[0][0] for k, v in P['names'].items()}; R2U = {}
for k, v in P['names'].items():
    for r, n in v: R2U.setdefault(r, k)
for a, b in [x[:2] for x in rd(H + '/name_tr.tsv')]: U2R.setdefault(a, b); R2U.setdefault(b, a)   # name_tr.tsv: UK name, RU name
VU2R = {k: v[0][0] for k, v in P['values'].items()}; VR2U = {}
for k, v in P['values'].items():
    for r, n in v: VR2U.setdefault(r, k)
for a, b in [x[:2] for x in rd(H + '/val_tr.tsv')]: VU2R.setdefault(a, b); VR2U.setdefault(b, a)
MAP = {}
for x in rd(H + '/map.tsv'): MAP[x[0]] = (x[1], x[2], x[3] if len(x) > 3 else '')
UNIT_U2R = [('об/хв', 'об/мин'), ('уд/хв', 'уд/мин'), ('ход/хв', 'ход/мин'), ('ходів/хв', 'ходов/мин'), ('год.', 'ч'), ('год', 'ч'), ('хв.', 'мин'), ('хв', 'мин'),
            ('дб(A)', 'дБ(A)'), ('дБ(А)', 'дБ(A)'), ('Н·м', 'Н·м'), ('шт.', 'шт.'), ('градусів', 'градусов'), ('с', 'с')]
TODO = collections.Counter()
def norm(v):
    v = v.replace('\u00a0', ' ')
    v = re.sub(r'(?<=\d) ?W\b', ' Вт', v); v = re.sub(r'(?<=\d) ?J\b', ' Дж', v); v = re.sub(r'(?<=\d) ?mm\b', ' мм', v); v = re.sub(r'(?<=\d) ?m\b', ' м', v); v = re.sub(r'(?<=\d) ?V\b', ' В', v).replace('дб(A)', 'дБ(A)').replace('дБ(А)', 'дБ(A)')
    v = re.sub(r'(?<![\d,.])([1-9]\d{0,2})\.(\d{3})(?![\d,])', r'\1\2', v); v = re.sub(r'(?<![\d,.])([1-9]\d{0,2})\.(\d{3})(?![\d,])', r'\1\2', v)  # 4.000 -> 4000, 0.520 stays
    v = re.sub(r'\s*\u2013\s*', ' - ', v).replace('  ', ' ')
    return v.strip(' ,;')
def num_only(v): return not re.search(r'[A-Za-zА-Яа-яЁёІіЇїЄєҐґ]', re.sub(r'\b(Вт|кг|мм|Дж|об/мин|об/хв|В|м|г)\b', '', v))
def tr_val(v, to_ru):
    D = VU2R if to_ru else VR2U
    if v in D: return D[v]
    if num_only(v): return v
    w = v
    for a, b in UNIT_U2R: w = re.sub(r'(?<![А-Яа-яІіЇїЄєҐґ])' + re.escape(a if to_ru else b) + r'(?![А-Яа-яІіЇїЄєҐґ])', b if to_ru else a, w)
    if not re.search(r'[А-Яа-яЁёІіЇїЄєҐґ]{3,}', re.sub(r'\b(об/мин|уд/мин|об/хв|уд/хв|мин|хв|год|ход/мин|Вт|кг|мм|Дж|дБ|шт)\b', '', w)): return w
    TODO[('val', 'uk->ru' if to_ru else 'ru->uk', v)] += 1; return None
def tr_name(n, to_ru):
    D = U2R if to_ru else R2U
    if n in D: return D[n]
    TODO[('name', 'uk->ru' if to_ru else 'ru->uk', n)] += 1; return None
VIBS = ('Загальні показники вібрації', 'Інформація про вібрацю та шум', 'Общие значения вибрации', 'Значения шума/вибрации', 'Информация о шуме/вибрации', 'Інформація про шум/вібрацію')
def is_vib_sec(s): return any(s.startswith(x) for x in VIBS)
def mode(sec):
    i = sec.find('('); return sec[i + 1:].strip()[:-1].strip() if i >= 0 and sec.rstrip().endswith(')') else ''
OT = {}
for x in rd(H + '/other_tr.tsv'):
    if len(x) >= 3: OT[x[0]] = (x[1], x[2])
LATU = [(r'\bmm\b', 'мм', 'мм'), (r'\bcm\b', 'см', 'см'), (r'\bkg\b', 'кг', 'кг'), (r'\bg\b', 'г', 'г'), (r'\bW\b', 'Вт', 'Вт'), (r'\bV\b', 'В', 'В'), (r'\bm\b', 'м', 'м'),
        (r'\bnm\b', 'нм', 'нм'), (r'\bmW\b', 'мВт', 'мВт'), (r'\bs\b', 'с', 'с'), (r'\bh\b', 'ч', 'год'), (r'\bmin\b', 'мин', 'хв'), (r'\bAh\b', 'А·ч', 'А·год'), (r'\bNm\b', 'Н·м', 'Н·м'),
        (r'\bJ\b', 'Дж', 'Дж'), (r'\bl\b', 'л', 'л'), (r'\bdB\(A\)', 'дБ(A)', 'дБ(A)'), (r'\bm/s²', 'м/с²', 'м/с²'), (r'\bmbar\b', 'мбар', 'мбар'), (r'\bhPa\b', 'гПа', 'гПа'), (r'\bl/s\b', 'л/с', 'л/с'), (r'\bm³/h\b', 'м³/ч', 'м³/год')]
def min1(name_ru):
    n = (name_ru or '').lower()
    return ('ход/мин', 'ход/хв') if 'ход' in n and 'холост' not in n or 'ходов' in n or 'ходів' in n else ('уд/мин', 'уд/хв') if 'удар' in n else ('кол/мин', 'кол/хв') if 'колеб' in n else ('об/мин', 'об/хв')
def other_val(v, name_ru):
    v = re.sub(r'(?<![\d.,])([1-9]\d{0,2})[. ](\d{3})\b', r'\1\2', v.replace('\u00a0', ' '))
    u = min1(name_ru)
    if re.search(r'min-1|min\^-1|/min\b|1/min', v):
        base = re.sub(r'\s*(min-1|min\^-1|1/min|/min)\s*', ' ', v).strip()
        if not re.search(r'[A-Za-z]', base): return norm(base + ' ' + u[0]), norm(base + ' ' + u[1])
    if v in OT: return norm(other_fix(OT[v][0])), norm(other_fix(OT[v][1]))
    r, k = v, v
    for pat, a, b in LATU: r = re.sub(pat, a, r); k = re.sub(pat, b, k)
    r = r.replace('.', ','); k = k.replace('.', ',')
    if re.search(r'[A-Za-z]{3,}', re.sub(r'\b(IP\d+|LR\d+|AAA?|SDS|plus|max|UNC|UNF|Li-Ion|Bluetooth|DIN|M\d+)\b', '', r)): TODO[('val', 'other', v)] += 1; return None, None
    return norm(r), norm(k)
def other_fix(s): return re.sub(r'(?<=\d) (?=\d{3}\b)', '', s)
def rows_pair(f):
    """[(sec_uk, sec_ru, name_uk, name_ru, val_uk, val_ru)] of the base pages"""
    U, R = f['uk'], f['ru']; out = []
    if U and R and f['aligned']:
        for x, y in zip(U['specs'], R['specs']): out.append((x[0], y[0], x[1], y[1], norm(x[2]), norm(y[2])))
    elif U:
        for x in U['specs']:
            sr = next((k for k, v in P['sections'].items() if False), None)
            out.append((x[0], (P['sections'].get(x[0]) or [[None]])[0][0], x[1], tr_name(x[1], True), norm(x[2]), tr_val(norm(x[2]), True)))
    elif not U and not R and f['other']:
        o = f['other'][0]
        for x in o['specs']:
            nm = OT.get(x[1]); 
            if not nm: TODO[('name', 'other', x[1])] += 1; continue
            vr, vu = other_val(x[2], nm[0])
            out.append(('', '', nm[1], nm[0], vu, vr))
    elif R:
        rs = {}
        for k, v in P['sections'].items():
            for r, n in v: rs.setdefault(r, k)
        for y in R['specs']: out.append((rs.get(y[0]), y[0], tr_name(y[1], False), y[1], tr_val(norm(y[2]), False), norm(y[2])))
    return out
def plain(x): return x and re.sub(r'\s+', ' ', x.replace('\u2013', '-').replace('\u2014', '-').replace('\u2019', "'").replace('\u02bc', "'")).strip()
CANON = {}
for x in rd(H + '/canon.tsv'): CANON[(plain(x[0]), plain(x[1]))] = (x[2], x[3])
UNITS = {'кг': ('кг',), 'Вт': ('Вт', 'W'), 'Дж': ('Дж', 'J'), 'мм': ('мм',), 'об/мин': ('об/мин', 'об/хв'), 'об / хв': ('об/хв', 'об/мин'), 'м': ('м',), 'Нм': ('Нм', 'Н·м'), 'А/ч': ('А·ч', 'Ач'), 'А / ч': ('А·год', 'Аг')}
def fix_row(r):
    ru, uk = plain(r[0]), plain(r[1])
    c = CANON.get((ru, uk)) or CANON.get((ru, '*')) or CANON.get(('*', uk))
    if c: ru, uk = c
    vals = [r[2], r[3]]
    mr, mu = re.search(r', ([^,]+)$', ru or ''), re.search(r', ([^,]+)$', uk or '')
    if mr and mu and mr.group(1) in UNITS and mu.group(1) in UNITS:
        alts = set(UNITS[mr.group(1)] + UNITS[mu.group(1)])
        pat = r'\s*(%s)\s*$' % '|'.join(re.escape(a) for a in sorted(alts, key=len, reverse=True))
        cut = [re.sub(pat, '', v).strip() if v else v for v in vals]
        if all(v is None or (re.search(r'\d', v) and not re.search(r'[A-Za-zА-Яа-яЁёІіЇїЄєҐґ]', v)) for v in cut): vals = cut
        else: ru, uk = ru[:mr.start()], uk[:mu.start()]
    def num_fix(v):
        if v is None: return v
        v = re.sub(r'(?<![\d.,])([1-9]\d{0,2})[ ,.](\d{3})(?![\d,.])', r'\1\2', v) if re.search(r', (Вт|об/мин|кг|мм|Дж|м)$', ru or '') and not re.search(r', (кг|Дж)$', ru) else v
        return re.sub(r'(?<=\d)\.(?=\d)', ',', v) if re.fullmatch(r'[\d.\s\-/]+', v) else v
    vals = [num_fix(v) for v in vals]
    vals = [re.sub(r'^(\d+(?:,\d+)?) - \1(\s|$)', r'\1\2', v).strip() if v else v for v in vals]   # Bosch "6500 - 6500"
    if all(v is not None and re.fullmatch(r'0(\s*\S+)?', v) for v in vals): vals = [None, None]   # Bosch "0 об/мин" = no value
    return [ru, uk, vals[0], vals[1]]
def build(f):
    res = []; vib = collections.OrderedDict(); noise = {}
    for su, sr, nu, nr, vu, vr in rows_pair(f):
        vs = (su or '') if is_vib_sec(su or '') else ''
        VN = ('Емісійний показник вібрації', 'Значение вибрации', 'Похибка K', 'Неточность K', 'Коэффициент неточности K', 'Рівень звукового тиску', 'Уровень звукового давления', 'Рівень потужності звуку', 'Рівень звукової потужності', 'Уровень звуковой мощности')
        if is_vib_sec(su or '') or is_vib_sec(sr or '') or (nu or '').startswith(VN) or (nr or '').startswith(VN):
            key = (mode(su or ''), mode(sr or ''))
            if (nu or '').startswith(('Рівень звукового тиску',)) or (nr or '').startswith('Уровень звукового давления'): noise['p'] = [vu, vr]; continue
            if (nu or '').startswith(('Рівень потужності звуку', 'Рівень звукової потужності')) or (nr or '').startswith(('Уровень звуковой мощности', 'Уровень мощности звука')): noise['w'] = [vu, vr]; continue
            if (nu or '').startswith('Похибка K') or (nr or '').startswith(('Неточность K', 'Коэффициент неточности K', 'Погрешность K')):
                if 'p' in noise and 'k' not in noise and not vib: noise['k'] = [vu, vr]
                elif key in vib: vib[key]['k'] = [vu, vr]
                else: noise['k'] = noise.get('k') or [vu, vr]
                continue
            if 'вібрац' in (nu or '').lower() or 'вибрац' in (nr or '').lower(): vib.setdefault(key, {})['v'] = [vu, vr]; continue
        if not nu and not nr: continue
        m = MAP.get(nu) or MAP.get(nr)
        if m: res.append([m[0], m[1], vr, vu])
        else: res.append([nr, nu, vr, vu])
    def pm(v, k, lang):
        if not v or v[lang] is None: return None
        return v[lang] if not k or k[lang] is None else '%s ± %s' % (re.sub(r'\s*(м/с²|дБ\(A\))\s*$', '', v[lang]), k[lang])
    if vib:
        parts = [[], []]
        for (mu, mr), x in vib.items():
            for lang, mo in ((0, mu), (1, mr)):
                s = pm(x.get('v'), x.get('k'), lang)
                if s: parts[lang].append(('%s: %s' % (mo[0].lower() + mo[1:], s)) if mo else s)
        unit = lambda x: x if 'м/с' in x else x + ' м/с²'
        parts = [list(dict.fromkeys(unit(x) for x in ps)) for ps in parts]
        res.append(['Уровень вибрации', 'Рівень вібрації', '; '.join(parts[1]) or None, '; '.join(parts[0]) or None])
    for k, n in (('p', ('Уровень звукового давления', 'Рівень звукового тиску')), ('w', ('Уровень звуковой мощности', 'Рівень звукової потужності'))):
        if k in noise: res.append([n[0], n[1], pm(noise[k], noise.get('k'), 1), pm(noise[k], noise.get('k'), 0)])
    res = [fix_row(r) for r in res]
    # one name once: values of the same name are joined (Bosch repeats a row in two sections)
    out = collections.OrderedDict()
    for r in res:
        k = (r[0], r[1])
        if k in out:
            if r[2] and r[2] not in (out[k][2] or ''): out[k][2] = (out[k][2] + '; ' if out[k][2] else '') + r[2]
            if r[3] and r[3] not in (out[k][3] or ''): out[k][3] = (out[k][3] + '; ' if out[k][3] else '') + r[3]
        else: out[k] = list(r)
    return list(out.values())
A = {pid: build(f) for pid, f in F.items()}
json.dump(A, open(W + '/attrs.json', 'w'), ensure_ascii=False, indent=0)
with open(W + '/attrs_todo.tsv', 'w') as o:
    for (kind, d, s), n in TODO.most_common(): o.write('%s\t%s\t%d\t%s\n' % (kind, d, n, s))
st = collections.Counter(len(v) for v in A.values())
print('cards with rows', sum(1 for v in A.values() if v), 'rows', sum(len(v) for v in A.values()), 'todo', len(TODO), 'missing parts', sum(1 for v in A.values() for r in v if None in r))
