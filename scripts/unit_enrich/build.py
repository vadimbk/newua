#!/usr/bin/env python3
"""build.py <dir>: facts.json + class.json + tm.tsv + attr_map.tsv -> content.json for unit_enrich.php:
pid -> desc {2,3} (full new text) or append {2,3} (block added to the present text), attrs [[ids or new name pair, ru, uk, mode]]."""
import json, os, re, sys, collections, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from units import conv, left
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(f'{D}/facts.json')); C = json.load(open(f'{D}/class.json')); CARD = json.load(open(f'{D}/cards_ls.json'))
TM = {}
for fn in (f'{D}/tm.tsv', f'{HERE}/tm_fix.tsv'):  # tm_fix.tsv: my corrections of the translations, win over tm.tsv
    if os.path.exists(fn):
        for l in open(fn):
            c = l.rstrip('\n').split('\t')
            if len(c) == 4: TM[(c[0], c[1])] = (c[2], c[3])
MAP = []
for l in open(f'{HERE}/attr_map.tsv'):
    if l.startswith('#') or not l.strip(): continue
    p, a, m = l.rstrip('\n').split('\t'); MAP.append((re.compile(p), a, m))
miss = collections.Counter()
def tr(k, s, lang):
    if (k, s) in TM: return TM[(k, s)][0 if lang == 'ru' else 1]
    if k == 'v' and not left(s): return conv(s, lang)
    if (k, s) not in miss or True: miss[(k, s)] += 1
    return None
def fix(t):  # tidy of translated values: unit after conversion, spaces around the slash of ranges
    from units import fahr
    t = re.sub(r'[;,]\s*(?:погрешность|похибка) (?=[\u00b1(])', '; ', t); t = re.sub(r'^(?:погрешность|похибка) (?=\u00b1)', '', t)
    t = re.sub(r'(?<=[\d)])\s*[xх]\s*(?=\d)', ' × ', fahr(t)); t = re.sub(r'(?<=\d) [xх] (?=[А-Яа-я])', ' × ', t)
    return re.sub(r'\s+', ' ', t).strip().rstrip(';,')
def skip_row(a, b): return '\u00b0F' in b and '\u00b0C' not in b or re.search(r'\(\u00b0F\)', a)
def cap(s): return s[:1].upper() + s[1:]
def lines(rows, lang):
    """rows -> [(name, value)] merged by name; '+' rows apart as functions"""
    sp = collections.OrderedDict(); fn = []; kit = None
    for a, b in rows:
        if skip_row(a, b): continue
        if re.search('accessor', a, re.I) and re.search('^standard|^accessor', a, re.I): kit = tr('v', b, lang); continue
        n = tr('p', a, lang)
        if n is None: continue
        n = re.sub(r',?\s*\((?:В|А|Ом|Ф|Гц|Гн|°C)\)$', '', n)
        if b == '+': fn.append(n); continue
        v = tr('v', b, lang)
        if not v: continue
        sp.setdefault(n, []); v = fix(v)
        if v not in sp[n]: sp[n].append(v)
    return [(n, '; '.join(v)) for n, v in sp.items()], list(dict.fromkeys(fn)), kit
E_ = lambda s: html.escape(s, quote=False)
H = {'ru': ('Технические характеристики', 'Функциональные возможности', 'Комплектация', 'Дополнительные характеристики'), 'uk': ('Технічні характеристики', 'Функціональні можливості', 'Комплектація', 'Додаткові характеристики')}
def ul(x): return '<ul>\n' + ''.join(f'<li>{i}</li>\n' for i in x) + '</ul>\n'
def full(pid, f, lang):
    name = html.unescape(CARD[pid]['d']['2' if lang == 'ru' else '3']['name']).strip().rstrip('.')
    intro = [tr('i', s, lang) for s in f['intro']]; ok = [x for x in intro if x]
    sp, fn, kit = lines(f['rows'], lang)
    h = f'<p><strong>{E_(name)}.</strong> {E_(" ".join(ok))}</p>\n'
    if sp: h += f'<h2>{H[lang][0]}:</h2>\n' + ul(f'{E_(n)}: {E_(v)}' for n, v in sp)
    fe = []
    low = {re.sub(r'\W', '', x.lower()) for x in fn}
    for s in f['feat'][:24]:
        if re.search(r'^(Certific|Patent|Occupied,|ACP,|\d+%? of|Video)|: ?$|,$', s): continue
        t = tr('f', s, lang) if len(s) < 420 else None
        have = ' | '.join([x.lower() for x in fn + fe] + [f'{a} {b}'.lower() for a, b in sp] + [' '.join(ok).lower()])
        if t and all(re.sub(r'\s*\(.*?\)', '', q).strip().lower() in have for q in re.split(r'\s*/\s*', t.rstrip('.'))): continue  # said already
        if t and re.sub(r'\W', '', t.lower()) not in low: low.add(re.sub(r'\W', '', t.lower())); fe.append(cap(t.rstrip('.') if t.count('. ') == 0 else t))
    if fn or fe: h += f'<h2>{H[lang][1]}:</h2>\n' + ul(E_(cap(x)) for x in fn + fe)
    if kit: h += f'<h2>{H[lang][2]}:</h2>\n' + ul(E_(cap(x.strip())) for x in re.split(r'[,;]\s*(?![^()]*\))', kit) if x.strip())
    return h.strip()
def pieces(a, b):
    """function rows that name several functions at once: 'Data hold/Auto power off' -> each of them"""
    return [x.strip() for x in re.split(r'\s*/\s*(?!min|off|backlight$)|,\s*', a) if x.strip()] if b == '+' else [a]
def attrs(f):
    o = collections.OrderedDict(); psu = any(re.match('setting accuracy', a, re.I) for a, _ in f['rows'])
    for a, b in f['rows']:
        if skip_row(a, b): continue
        for part in ([a] + pieces(a, b) if b == '+' else [a]):
            q = part.lower()
            for rx, ids, mode in MAP:
                if not rx.search(q): continue
                yes = mode in ('yes', 'yes_auto')
                if yes:
                    if mode == 'yes_auto': r, u = 'Автоматический', 'Автоматичний'
                    else: r = u = '+'
                    if b.startswith('\u00b1') or 'accuracy' in b and mode != 'yes': continue
                else:
                    if b == '+': continue
                    if mode == 'psu' and not psu: continue
                    if ids.startswith('23,') and not re.search(r'batter|\bAAA?\b|adap|USB|CR2|LR|6F22|\d\s*V\b|AC|lithium|Li-', b): break
                    if mode in ('value', 'psu', 'range', 'display'): r, u = tr('v', b, 'ru'), tr('v', b, 'uk')
                    elif mode == 'size':
                        m = re.findall(r'(\d+(?:\.\d+)?)\s*(?:mm|m|cm)?', b); r = u = None
                        if len(m) >= 2 and len(m) <= 3 and 'cm' not in b: r = u = ' × '.join(x.replace('.', ',') for x in m) + ' мм'
                    elif mode == 'weight':
                        m = re.fullmatch(r'(?:about|around|approx\.?)?\s*(\d+(?:\.\d+)?)\s*(kg|g)\b(?:\s*\(.*\))?', b, re.I); r = u = None
                        if m: r = u = m.group(1).replace('.', ',') + (' кг' if m.group(2).lower() == 'kg' else ' г')
                    elif mode in ('mm', 'nm', 'watt'):
                        m = re.fullmatch(r'(?:\D{0,3})(\d+(?:\.\d+)?(?:\s*[~-]\s*\d+(?:\.\d+)?)?)\s*(?:mm|nm|W)\D*', b); r = u = m.group(1).replace('.', ',') if m else None
                    else: r = u = None
                if not r or not u: break
                r, u = fix(r), fix(u)
                if ids.startswith('22,') and '\u00b0' not in r: r, u = (re.sub(r'^(-?\d+\s*~\s*\d+)', r'\1 \u00b0C', x) for x in (r, u))
                if len(r) > 130 and not ids.startswith('3824') and '\u00b1' not in r: break
                if b.startswith('accuracy') and mode == 'value' and not re.search('ccuracy', a): break
                k = ids if ids != '2676,15' or f['page'][0] == 'i' else '15,2676'
                if ids.split(',')[0] in ('12', '13', '16', '17', '18', '19', '20', '21') and re.match(r'^\d[\d,.]* ?[А-Яа-я]+(;|$)', r): r, u = 'до ' + r, 'до ' + u
                if k in o:
                    if r not in o[k][0].split('; ') and not yes and mode in ('value',): o[k][0] += '; ' + r; o[k][1] += '; ' + u
                else: o[k] = [r, u, mode]
                break
    return [[k] + v for k, v in o.items()]
LABEL = {'ru': [('вес|масса', r'(?:Вес|Масса)(?![а-я])'), ('габарит|размер', r'(?:Габарит\w*|Размер\w*)')], 'uk': [('вага|маса', r'(?:Вага|Маса)(?![а-яі])'), ('габарит|розмір', r'(?:Габарит\w*|Розмір\w*)')]}
def nm(x): return sorted(float(v.replace(',', '.')) for v in re.findall(r'\d+(?:[.,]\d+)?', x))
def merge(old, sp, lang):
    """rows missing in the present text: a weight or size that differs is corrected in place, a parameter the text already
    has under the same name is left alone, the rest is returned for the additional block"""
    rest = []; txt = html.unescape(re.sub(r'<[^>]+>', '\n', old)); log = []
    for n, v in sp:
        c = next((x for x in LABEL[lang] if re.search(x[0], n.lower()) and not re.search('диспл|экран|екран', n.lower())), None)
        if c:
            rx = re.compile(r'(>\s*(?:<(?:strong|b)>)?' + c[1] + r'(?![^<:]{0,40}(?:диспл|экран|екран|упаков))[^<:]{0,40}(?:</(?:strong|b)>)?\s*(?::|</(?:strong|b)>\s*:|</td>\s*<td[^>]*>)(?:</(?:strong|b)>)?\s*(?:&nbsp;)?)([^<]*\d[^<]*)(<)')
            m = rx.findall(old)
            if not m: 
                if not re.search(c[1], txt): rest.append((n, v))
                continue
            a, b = nm(html.unescape(m[0][1])), nm(v)
            if len(m) > 1 or (len(a) == len(b) and all(abs(x - y) <= .03 * max(x, y) for x, y in zip(a, b))): continue
            if len(a) != len(b) or 'кг' in m[0][1] and 'кг' not in v: continue
            old = rx.sub(lambda q: q.group(1) + E_(v) + q.group(3), old, 1); log.append((n, m[0][1], v)); continue
        w = re.split(r'[ (,:/]', n.lower())[0][:9]; w2 = n.lower()[:14]
        if re.search(r'(^|\n)\s*[-*]?\s*' + re.escape(w2), txt.lower()): continue
        rest.append((n, v))
    return old, rest, log
if __name__ == '__main__':
    R = {}; n = collections.Counter(); FIX = []
    for pid, f in F.items():
        k = C[pid][0]; r = dict(name=f['name'], page=f['page'], model=f['model'], cls=k, attrs=attrs(f))
        if k == 'replace': r['desc'] = {'2': full(pid, f, 'ru'), '3': full(pid, f, 'uk')}
        elif k == 'append':
            rows = [f['rows'][i] for i in C[pid][5]]; b = {}; ed = {}
            for l, lang in (('2', 'ru'), ('3', 'uk')):
                sp, fn, kit = lines([x for x in rows if not re.search('accessor', x[0], re.I)], lang); old = CARD[pid]['d'][l]['description']
                new, sp, log = merge(old, sp, lang)
                if log: ed[l] = new; n['fixed in place ' + lang] += len(log); FIX.append((pid, f['model'], lang, log))
                if sp: b[l] = f'<h2>{H[lang][3]}:</h2>\n' + ul(f'{E_(x)}: {E_(v)}' for x, v in sp).strip()
            if ed and len(ed) != 2: ed = {}; n['fix in one language only, skipped'] += 1
            if len(b) == 2: r['append'] = b
            if ed: r['edit'] = ed
        R[pid] = r; n[k] += 1; n['attr rows'] += len(r['attrs'])
    for l in list(open(f'{HERE}/extra_attrs.tsv'))[1:]:  # thermal cameras: attributes only
        c = l.rstrip('\n').split('\t'); R.setdefault(c[0], dict(name=c[5], page='c/' + c[5], model=c[5], cls='extra', attrs=[]))['attrs'].append(c[1:5])
    json.dump(R, open(f'{D}/content.json', 'w'), ensure_ascii=False, indent=1)
    json.dump(FIX, open(f'{D}/fixed_in_place.json', 'w'), ensure_ascii=False, indent=1)
    print(dict(n), 'untranslated', len(miss)); print(miss.most_common(12))
