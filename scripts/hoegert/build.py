#!/usr/bin/env python3
"""build.py <work dir> [--only=pid,pid] [--part=N]: all cards are built; --only writes text jobs just for the series of these cards; series answered in build/texts/*.tsv get no job;
--jobs=<dir below build, default jobs> --first=<number of the first part>; --reserved=<job files>: series sent to writers already (not answered yet) keep their number and get no new job: HOEGERT card plan from the collected facts -> <work dir>/build/

Inputs (made by the fetch and facts scripts of this folder): dump_ls_1.json (cards), maker/match.json, maker/maker.json (hoegert.com),
shop.json (shop.hoegert.com), eopt.json (eopt.ua pages), dict/dict.json (Polish attribute names and values -> RU, UK; dict.py).
Outputs:
  cards.json   pid -> {attrs [[RU name, UK name, ru, uk]], kit {src, 2: [], 3: []}, series, keep_text, notes}
  conflicts.tsv  values the maker contradicts (the maker value is written)
  series.json  S<n> -> {cards, tokens}; jobs/part_NN.txt: one block of facts per series for the text writer (one LLM run per text)
Rules (Vadym 2026-12-21/22): specs only in attributes, all values; kit = eopt kit table first, then the maker, then the old card;
purpose and kit are text blocks, never attributes; names, prices, stock, codes, URLs, categories are not touched.
"""
import collections, difflib, html, json, os, re, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lib'))
import kit_purpose as KP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canon as CN

W = sys.argv[1]; OPT = {a[2:].split('=')[0]: a.split('=', 1)[1] if '=' in a else '1' for a in sys.argv[2:] if a[:2] == '--'}
B = W + '/build'; JOBS = B + '/' + OPT.get('jobs', 'jobs'); os.makedirs(JOBS, exist_ok=True)
D = json.load(open(W + '/dump_ls_1.json')); M = json.load(open(W + '/maker/match.json')); O = json.load(open(W + '/maker/maker.json'))
E = json.load(open(W + '/eopt.json')); S = json.load(open(W + '/shop.json')); DI = json.load(open(W + '/dict/dict.json'))
OID = {o['id']: k for k, o in O.items()}
DONE = {l.split('\t', 1)[0] for f in (os.listdir(B + '/texts') if os.path.isdir(B + '/texts') else []) for l in open(B + '/texts/' + f, encoding='utf-8') if l.count('\t') == 11}   # answered series are never sent again
IDS = sorted(D, key=int); ARTS = {M[c]['art'].upper() for c in D if c in M}; ONLY = set(OPT['only'].split(',')) if 'only' in OPT else None

ws = lambda s: re.sub(r'\s+', ' ', (s or '').replace('\xa0', ' ').replace('\u200b', '')).strip()
plain = lambda s: ws(html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(html.unescape(s or '')))))
key = lambda s: re.sub(r'[\W_]+', '', html.unescape(s).lower().replace('\u0451', '\u0435'))
pair = lambda ru, uk: key(ru) + '|' + key(uk)
NUM = lambda s: sorted(re.sub(r'[.,]0+$', '', x.replace(',', '.')) for x in re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'(?<=\d) (?=\d{3}\b)', '', s or '')))
UNIT = [(r'\bmAh\b', 'мАч', 'мА·год'), (r'\bAh\b', 'Ач', 'А·год'), (r'\bNm\b', 'Нм', 'Нм'), (r'\bmm\b', 'мм', 'мм'), (r'\bcm\b', 'см', 'см'), (r'\bkg\b', 'кг', 'кг'),
        (r'\bkW\b', 'кВт', 'кВт'), (r'\bW\b', 'Вт', 'Вт'), (r'\bV\b', 'В', 'В'), (r'\bA\b', 'А', 'А'), (r'\bg\b', 'г', 'г'), (r'\bm\b', 'м', 'м'), (r'\bbar\b', 'бар', 'бар'),
        (r'\bszt\.?', 'шт.', 'шт.'), (r'\bRPM\b|\bobr/min\b', 'об/мин', 'об/хв'), (r'\blm\b', 'лм', 'лм')]


def units(v, lang):
    for p, ru, uk in UNIT: v = re.sub(p, ru if lang == 2 else uk, v)
    return v


def unit_of(name):
    m = re.search(r',\s*([^,]+)$', name); return m[1].strip().lower() if m else ''


def mk(c):
    """maker facts of a card: hoegert.com product of the match, else None"""
    m = M[c]; return O.get(OID[m['maker'][0]]) if m['maker'] and m['maker'][0] in OID else None


def eo(c):
    """the eopt page of the card; a set without its own page has the page of a size sibling set (match.py eopt_size), its sizes replaced"""
    m = M[c]; e = E.get(m['eopt'].rsplit('/', 1)[-1]) if m['eopt'] else None
    if e: e = dict(e, slug=m['eopt'].rsplit('/', 1)[-1])
    if e and m.get('eopt_size'):
        a, b = m['eopt_size']; e = json.loads(json.dumps(e))
        sub = lambda t: re.sub(r'(?<![A-Za-z0-9])%s(?![A-Za-z0-9])' % re.escape(a), b, re.sub(r'(?<![A-Za-z0-9])%s(?![A-Za-z0-9])' % re.escape(a.replace('-', ' / ')), b.replace('-', ' / '), t))
        def walk(x, k=''):
            if isinstance(x, dict): return {kk: (v if kk in ('images', 'url') else walk(v, kk)) for kk, v in x.items()}   # pictures and links stay
            if isinstance(x, list): return [walk(v, k) for v in x]
            return sub(x) if isinstance(x, str) else x
        e = walk(e); e['sibling'] = True; e['own_size'] = b
    return e


def old_attrs(c):
    a = collections.OrderedDict()
    for aid, lang, name, text in D[c]['attrs']:
        r = a.setdefault(aid, ['', '', '', '']); l = int(lang); r[0 if l == 2 else 1] = html.unescape(name); r[2 if l == 2 else 3] = html.unescape(text)
    return [r for r in a.values() if all(x.strip() for x in r)]


# eopt feed <param> per offer page: the value of that very article (one value per name). The page shows the values of the whole
# product line it belongs to: "Размер профиля 3 - 8" on a SL 5 x 100 screwdriver, "Длина L 19 - 50" on one 20 mm socket (2026-12-22)
FEED = {}
for _o in ET.parse(W + '/eopt_feed.xml').getroot().iter('offer'):
    FEED[(_o.findtext('url') or '').strip().rsplit('/', 1)[-1]] = {key(p.get('name') or ''): ws(html.unescape(html.unescape(p.text or ''))) for p in _o.iter('param')}
RANGE = re.compile(r'\s*\d+(?:[.,]\d+)?\s*-\s*\d+(?:[.,]\d+)?\s*')


def eopt_attrs(e, notes=None, fed=None):
    if not e or 'ru' not in e or 'uk' not in e: return []
    out = []; f = FEED.get(e.get('slug', ''), {}) if not e.get('sibling') else {}
    # a set: its ranges are the sizes of its parts ("Размеры шестигранных ключей для наборов 1,5 - 8"), the feed keeps the first one only
    st = 'набор' in e['ru'].get('name', '').lower() or any(key(n) == key('Количество позиций в наборе') for n, _ in e['ru']['feats'])
    for (nr, vr), (nu, vu) in zip(e['ru']['feats'], e['uk']['feats']):
        vr, vu = ', '.join(dict.fromkeys(vr)), ', '.join(dict.fromkeys(vu))
        nr = re.sub(r'^Колличество', 'Количество', nr)                     # an eopt typo
        fv = f.get(key(nu))
        # a range of the page is the line's range when the feed gives this article one value: the feed value is the card's
        if fv and (not st or key(nr) == key('Количество позиций в наборе')) and RANGE.fullmatch(vu) and not RANGE.fullmatch(fv) and re.fullmatch(r'[\d\s.,x\u00d7/"+-]+', fv) and re.search(r'\d', fv):
            if notes is not None: notes.append('eopt line range -> feed value: %s %s -> %s' % (nr, vr, fv))
            if fed is not None: fed.add(key(nr))
            vr = vu = re.sub(r'(?<=\d)\.(?=\d)', ',', fv) if ',' in vr or '.' not in vr else fv      # the site writes 4,8 as the RU pages do (UK pages and the feed: 4.8)
        if nr and nu and vr and vu: out.append([nr, nu, vr, vu])
    return out


# single screwdrivers: the tip and the blade length stand only in the maker's name ("Wkrętak płaski 5 x 100 mm", "Wkrętak torx T15,
# 100 mm", "Wkrętak płasko-krzyżowy, PH1/SL5 80 mm"); eopt pages give the line's profiles, sizes and types (Vadym 2026-12-22)
SD_PROF = {'SL': ('SL', 'SL', 'Шлицевые', 'Шліцеві'), 'PH': ('PH', 'PH', 'Крестовые', 'Хрестові'), 'PZ': ('PZ', 'PZ', 'Крестовые', 'Хрестові'),
           'T': ('TORX (Внеш.)', 'TORX (Зовн.)', 'Звездочка', 'Зірочка'), 'H': ('HEX (Внеш.)', 'HEX (Зовн.)', 'Шестигранные', 'Шестигранні')}
SD_MAT = [(r'(?i)chromowo-molibden|\bCrMo\b', 'Хромомолибденовая сталь', 'Хромомолібденова сталь'),
          (r'(?i)chromowo-wanad|\bCrV\b', 'Хромованадиевая сталь', 'Хромованадієва сталь'), (r'(?i)\bS2\b', 'Легированная сталь S2', 'Легована сталь S2')]


def sd_tips(n):
    """[(profile, size)], blade length of a single screwdriver from the maker's name, or None"""
    n = n.replace('\u00d7', 'x')
    if not re.match(r'(?i)(wkr[eę]tak\b(?! z )|T\d+\s*x\s*\d+)', n.strip()): return None
    num = lambda s: s.replace('.', ',')
    m = re.search(r'\b(PH|PZ)\s*(\d)\s*/\s*SL\s*(\d+(?:[.,]\d+)?)', n)
    if m: tips = [(m[1], m[2]), ('SL', num(m[3]))]
    elif re.search(r'\b(PH|PZ)\s*\d\b', n): m = re.search(r'\b(PH|PZ)\s*(\d)\b', n); tips = [(m[1], m[2])]
    elif re.search(r'(?i)\btorx\s*T(\d+)|^T(\d+)\s*x', n): m = re.search(r'(?i)\btorx\s*T(\d+)|^T(\d+)\s*x', n); tips = [('T', m[1] or m[2])]
    elif re.search(r'(?i)\bhex\s*(\d+(?:[.,]\d+)?)\s*mm', n): tips = [('H', num(re.search(r'(?i)\bhex\s*(\d+(?:[.,]\d+)?)', n)[1]))]
    elif re.search(r'(?i)p[lł]aski|do pobijania', n) and re.search(r'(\d+(?:[.,]\d+)?)\s*(?:mm)?\s*x\s*\d', n):
        tips = [('SL', num(re.search(r'(\d+(?:[.,]\d+)?)\s*(?:mm)?\s*x\s*\d', n)[1]))]
    else: return None
    ln = re.findall(r'(?<![\w.,])(\d{2,3})(?![\d.,])', re.sub(r'(?i)x', ' x ', n))
    return tips, (ln[-1] if ln else '')


def screwdriver(c, rows, notes):
    """rows of a single screwdriver rebuilt from its tip: type, profile, tip, profile size, blade width and length, total length, material"""
    o = mk(c)
    t = sd_tips(o['name']) if o and M[c]['how'] in ('exact', 'suffix') else None
    if not t: return rows
    tips, ln = t; ps = list(dict.fromkeys(p for p, _ in tips))
    tip = '/'.join(('T' if p == 'T' else p) + s for p, s in tips)
    typ = list(dict.fromkeys(SD_PROF[p][2:] for p in ps))
    want = collections.OrderedDict()
    want[key('Вид')] = ['Вид', 'Вид', 'Отвертки', 'Викрутки']
    want[key('Тип')] = ['Тип', 'Тип', ', '.join(x[0] for x in typ), ', '.join(x[1] for x in typ)]
    want[key('Профиль')] = ['Профиль', 'Профіль', ', '.join(SD_PROF[p][0] for p in ps), ', '.join(SD_PROF[p][1] for p in ps)]
    want[key('Тип наконечника')] = ['Тип наконечника', 'Тип наконечника', tip, tip]
    if len(tips) == 1: want[key('Размер профиля')] = ['Размер профиля', 'Розмір профілю', tips[0][1], tips[0][1]]
    if len(tips) == 1 and tips[0][0] == 'SL': want[key('Ширина стержня, мм')] = ['Ширина стержня, мм', 'Ширина стрижня, мм', tips[0][1], tips[0][1]]
    if ln: want[key('Длина стержня, мм')] = ['Длина стержня, мм', 'Довжина стрижня, мм', ln, ln]
    mat = next(((ru, uk) for p, ru, uk in SD_MAT if re.search(p, ' '.join(v for a, vs in o.get('attrs', []) if a.startswith('Materia') for v in vs))), None)
    if mat: want[key('Материал')] = ['Материал', 'Матеріал', mat[0], mat[1]]
    total = next((vs[0] for a, vs in o.get('attrs', []) if a in ('Długość [mm]', 'Długość całkowita [mm]') and vs and vs[0].isdigit() and ln and int(vs[0]) > int(ln)), '')
    out = []
    for r in rows:
        k = key(r[0])
        if k in (key('Размеры отверток'),) and len(tips) == 1: continue        # one tip: the tip row says it
        if k in (key('Размер профиля'), key('Ширина стержня, мм')) and k not in want: notes.append('screwdriver: dropped %s %s' % (r[0], r[2])); continue
        if k in (key('Длина, мм'), key('Длина общая, мм')):
            v = r[2].strip()
            if not total and (not v.isdigit() or not ln or int(v) <= int(ln)): notes.append('screwdriver: dropped %s %s (blade %s)' % (r[0], v, ln)); continue
            if total: continue
        if k in want:
            w = want.pop(k)
            if r[2] != w[2]: notes.append('screwdriver: %s %s -> %s' % (r[0], r[2], w[2]))
            out.append([r[0], r[1], w[2], w[3]]); continue
        out.append(r)
    if total: out.append(['Длина, мм', 'Довжина, мм', total, total])
    for w in want.values(): out.append(w); notes.append('screwdriver: added %s %s' % (w[0], w[2]))
    return out


# "Funkcje" of the maker mixes care labels, trades, standards and features: each value goes where it belongs
CARE = re.compile(r'(?i)^(?:nie (?:czy|biel|susz|pras|pra)|pras|suszenie|\d+\s*\u00b0C proces)')
TRADE = {'Budowa', 'Prace remontowe', 'Przemys\u0142 lekki', 'Magazyn/transport', 'Serwis mechaniczny', 'Uniwersalne', 'Outdoor', 'Ogrodnictwo/rolnictwo'}
NORM = re.compile(r'^(?:EN\b|S1P?$|S[35]$|SB$|SR[ABC]$|FO$|O$|P$|CE$|FT\b)')
CARE_PAIR, NORM_PAIR, FEAT_PAIR = ('\u0423\u0445\u043e\u0434 \u0437\u0430 \u0438\u0437\u0434\u0435\u043b\u0438\u0435\u043c', '\u0414\u043e\u0433\u043b\u044f\u0434 \u0437\u0430 \u0432\u0438\u0440\u043e\u0431\u043e\u043c'), ('\u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442', '\u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442'), ('\u041e\u0441\u043e\u0431\u0435\u043d\u043d\u043e\u0441\u0442\u0438', '\u041e\u0441\u043e\u0431\u043b\u0438\u0432\u043e\u0441\u0442\u0456')


FRAC = lambda v: re.sub(r'\b([1357])-(2|4|8|16|32)(?=["\u2033\u201d])', r'\1/\2', v)     # the maker writes 1/4" as 1-4"


def tr_value(n, v):
    x = DI['values'].get(n + '\t' + v)
    if x: return [FRAC(units(x[0], 2)), FRAC(units(x[1], 3))]
    if not re.search(r'[A-Za-z\u0100-\u017f]{2}', v): return [units(v, 2), units(v, 3)]


def maker_attrs(o):
    """translated maker attributes -> rows (one per RU+UK pair, values of several Polish fields joined), use values, kit values"""
    got, use, kit = collections.OrderedDict(), [], []
    for n, vals in (o or {}).get('attrs', []):
        t = DI['names'].get(n)
        if not t or t == 'SKIP': continue
        for v in vals:
            x = tr_value(n, v)
            if not x: continue
            dest = t
            if n.startswith('Funkcj'):
                if CARE.search(v): dest = CARE_PAIR
                elif v in TRADE: dest = 'USE'
                elif re.match(r'(?i)KAT\.', v): continue
                elif NORM.match(v): dest = NORM_PAIR
                else: dest = FEAT_PAIR
            if dest == 'USE': use.append(x)
            elif dest == 'KIT': kit.append(x)
            else: got.setdefault(tuple(dest), []).append(x)
    rows = []
    for (rn, un), xs in got.items():
        ru, uk = ', '.join(dict.fromkeys(x[0] for x in xs)), ', '.join(dict.fromkeys(x[1] for x in xs))
        u = unit_of(rn)                                     # the unit is in the name: cut it from the values
        if u: ru, uk = (re.sub(r'\s*' + re.escape(u) + r'\.?$', '', x, flags=re.I) for x in (ru, uk))
        rows.append([rn, un, ru, uk])
    if use: use = [[', '.join(dict.fromkeys(x[0] for x in use)), ', '.join(dict.fromkeys(x[1] for x in use))]]
    return rows, use, kit


def first_word(n): return key(re.split(r'[\s,]', n.strip())[0])


USED = collections.Counter()
for l in open(W + '/dict/our_pairs.tsv', encoding='utf-8'):
    x = l.rstrip('\n').split('\t'); USED[pair(x[0], x[1])] = int(x[2])
norm = lambda n: key(n.replace('\u00b2', '2').replace('\u00b3', '3'))
CANON, _n = {}, {}
for l in open(W + '/dict/all_pairs.tsv', encoding='utf-8'):                 # every attribute of the site, the most used name of a key wins
    x = l.rstrip('\n').split('\t')
    if len(x) == 3 and int(x[2]) > _n.get(norm(x[0]), -1): CANON[norm(x[0])] = (x[0], x[1]); _n[norm(x[0])] = int(x[2])
CANON, CBASE = CN.load(W + '/dict/all_pairs.tsv')
NO_OVERRIDE = {key('Количество в упаковке'), key('Количество в упаковке, шт')}   # eopt: pieces in a pack, the maker: packs


def same_attr(a, b):
    """one attribute under two names: the same RU or UK name (typos of eopt and of old imports), or a close name with the same value"""
    base = lambda n: key(re.sub(r',[^,]*$', '', n))
    if key(a[0]) == key(b[0]) or key(a[1]) == key(b[1]) or base(a[0]) == base(b[0]) and (unit_of(a[0]) == unit_of(b[0]) or not unit_of(a[0]) or not unit_of(b[0])): return True
    if a[2] != b[2] and (not NUM(a[2]) or NUM(a[2]) != NUM(b[2])): return False
    return first_word(a[0]) == first_word(b[0]) or difflib.SequenceMatcher(None, key(a[0]), key(b[0])).ratio() > .85


def broken_range(v):
    """eopt ranges are min/max of strings: "10 - 9" means sizes 9..32 or so, the true range is unknown"""
    m = re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*-\s*(\d+(?:[.,]\d+)?)\s*', v); return bool(m) and float(m[1].replace(',', '.')) > float(m[2].replace(',', '.'))


def numeric(v):
    """a number or a range of numbers, nothing else (standards, sizes like "3XL (58)" are text)"""
    return bool(re.fullmatch(r'[\d\s.,x\u00d7/+-]+', v or '')) and bool(re.search(r'\d', v))


def scaled(a, b):
    """the same quantity in another unit: 1200 mAh / 1,2 Ah, 1350 g / 1,35 kg"""
    x, y = NUM(a), NUM(b)
    try: return len(x) == len(y) and any(all(abs(float(p) - float(q) * k) < 1e-6 * max(1, float(p)) for p, q in zip(x, y)) for k in (1000, 0.001, 10, 0.1))
    except (ValueError, ZeroDivisionError): return False


def confirmed(o, v):
    """every number of the maker value stands also in the maker's own texts (page points, product sheets)"""
    t = ' '.join(o.get('points', []) + [ws(x['title'] + ' ' + x['text'] + ' ' + ' '.join(x['points'] + x['tech'])) for l in o.get('sheets', {}).values() for x in l]).replace(',', '.')
    return all(re.search(r'(?<![\d.])' + re.escape(n.replace(',', '.')) + r'(?![\d])', t) for n in re.findall(r'\d+(?:[.,]\d+)?', v))


EXTRA = {}; ALIAS = {}
AADD = {}
for _x in (l.rstrip('\n').split('\t') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attr_add.tsv'), encoding='utf-8') if l[0] != '#'):
    if len(_x) == 5: AADD.setdefault(_x[0], []).append(_x[1:3] + _x[3:5])
AFIX = {(x[0], key(x[1])): (x[2], x[3]) for x in (l.rstrip('\n').split('\t') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attr_fix.tsv'), encoding='utf-8') if l[0] != '#') if len(x) == 4}


QUAL = lambda n: [q for q in re.findall(r'\(([^)]*)\)', n.lower()) if re.search(r'[а-яa-z]{3}', q)]   # "(труба)", "(бетон)"; not a unit like "(°C)"


def merge(c, notes, conflicts):
    """final attribute rows of a card: eopt (all values) > old card; maker rows fill gaps, maker numbers beat contradicting ones
    unless the number of the card stands in a name (ours or the maker's) and the maker's does not"""
    e = eo(c); rows = []
    fed = set(); ea = eopt_attrs(e, notes, fed)
    for i, r in enumerate(ea + old_attrs(c)):
        if broken_range(r[2]): notes.append('broken eopt range dropped: %s %s' % (r[0], r[2])); continue
        # features of one eopt page are different features even with one value ("Длина, мм 150" and "Длина стержня, мм 150")
        # (a typo twin of one page with the same value is one feature: "Диапазон измерения / измерений сопротивления, МОм")
        # a typo twin, not another quantity: the same digits ("1-я / 2-я скорость"), the same мм / мм², nearly the same letters
        close = lambda x: difflib.SequenceMatcher(None, key(x[0]), key(r[0])).ratio() if re.findall(r'\d', x[0]) == re.findall(r'\d', r[0]) and bool(re.search('[\u00b2\u00b3]', x[0])) == bool(re.search('[\u00b2\u00b3]', r[0])) else 0
        if i < len(ea): d = next((x for x in rows if key(x[0]) == key(r[0]) or x[2] == r[2] and close(x) > .92), None); byname = True
        else:                                        # an old row joins the row of its own name first, a row of the same value only then
            d = next((x for x in rows if key(x[0]) == key(r[0]) or key(x[1]) == key(r[1])), None) or max([x for x in rows if close(x) > .92], key=close, default=None)
            byname = d is not None
            if d is None:
                d = next((x for x in rows if same_attr(x, r)), None)
                base = lambda n: key(re.sub(r',[^,]*$', '', n))
                byname = d is not None and (base(d[0]) == base(r[0]) and (unit_of(d[0]) == unit_of(r[0]) or not unit_of(d[0]) or not unit_of(r[0])) or difflib.SequenceMatcher(None, key(d[0]), key(r[0])).ratio() > .8 and QUAL(d[0]) == QUAL(r[0]))
        if d is None: rows.append(r); continue
        if key(d[0]) != key(r[0]): ALIAS.setdefault(c, []).append((r[0], d))      # texts name the merged row by its old name
        if key(d[0]) in fed and d[2] != r[2] and re.sub(r'[\s\u00a0]', '', r[2]) == d[2]: d[2], d[3] = r[2], r[3]   # the feed writes 50000, the card 50 000
        if USED[pair(r[0], r[1])] > USED[pair(d[0], d[1])] and byname and bool(re.search('[\u00b2\u00b3]', r[0])) == bool(re.search('[\u00b2\u00b3]', d[0])): d[0], d[1] = r[0], r[1]      # the name used more on the site, never мм -> мм² (a cross-section)
    o = mk(c); mr, use, kit = maker_attrs(o)
    if M[c]['how'] == 'sibling': mr = [r for r in mr if not re.match(r'(?i)размер|рост|обхват', r[0])]    # another size of the same model: its size is not ours
    if M[c]['how'] == 'set': mr, use, kit = set_maker_attrs(e)
    names = ' '.join([plain(D[c]['name'].get('2', '')), (o or {}).get('name', '')])
    for r in mr:
        cur = next((x for x in rows if same_attr(x, r) or key(x[0]) == key(r[0])), None)
        if cur:
            if key(cur[0]) != key(r[0]): ALIAS.setdefault(c, []).append((r[0], cur))
            if numeric(r[2]) and numeric(cur[2]) and NUM(r[2]) != NUM(cur[2]) and not scaled(r[2], cur[2]) and M[c]['how'] in ('exact', 'suffix') and key(cur[0]) not in NO_OVERRIDE:
                inname = lambda v: any(re.search(r'(?<![\d.,])' + re.escape(n) + r'(?![\d.,])', names) for n in re.findall(r'\d+(?:[.,]\d+)?', v))
                ours = lambda v: any(re.search(r'(?<![\d.,])' + re.escape(n) + r'(?![\d.,])', plain(D[c]['name'].get('2', ''))) for n in re.findall(r'\d+(?:[.,]\d+)?', v))
                # the feed is wrong now and then (HT6D316 "HOEGERT 26": feed 32, maker 26): the maker wins when our name holds its number, not the feed's
                if key(cur[0]) in fed and re.fullmatch(r'\d+(?:[.,]\d+)?', r[2].strip()) and ours(r[2]) and not ours(cur[2]):
                    notes.append('feed value replaced by the maker, our name agrees: %s %s / %s' % (cur[0], cur[2], r[2])); conflicts.append([c, M[c]['art'], cur[0], cur[2], r[2]]); cur[2], cur[3] = r[2], r[3]; continue
                if inname(cur[2]) and not inname(r[2]): notes.append('maker value not taken, the name agrees with ours: %s %s / %s' % (cur[0], cur[2], r[2])); continue
                if inname(r[2]) and not re.search(r'\d\s*-\s*\d', cur[2]): notes.append('maker value not taken, it is a number of the name: %s %s / %s' % (cur[0], cur[2], r[2])); continue
                if key(cur[0]).startswith(key('Диапазон')): continue
                if not re.search(r'\d\s*-\s*\d', cur[2]) and not confirmed(o, r[2]): notes.append('maker value not taken, not in its own texts: %s %s / %s' % (cur[0], cur[2], r[2])); continue
                conflicts.append([c, M[c]['art'], cur[0], cur[2], r[2]]); cur[2], cur[3] = r[2], r[3]
            continue
        rows.append(r); notes.append('maker: ' + r[0])
    out, seen = [], set(); extra = {'pack': [], 'care': []}
    for r in rows:                                   # names as the site has them: "Твёрдость" = "Твердость", "г/м²" = "г/м2", eopt UK typos
        if key(r[0]) == key('Штрих-код'): continue    # a code, not a parameter of the product
        # not parameters of the product: pack quantity, packaging, care go to the text (Vadym 2026-12-22)
        if re.match(key('Количество в упаковке'), key(r[0])) or re.match(key('Упаковка'), key(r[0])):
            # eopt has "Количество в упаковке, шт" and "Количество в упаковке" (two pack sizes): the text gets the first one, as before
            if not (re.match(key('Количество в упаковке'), key(r[0])) and any(re.match(key('Количество в упаковке'), key(x[0])) for x in extra['pack'])): extra['pack'].append(r)
            continue
        if key(r[0]) == key('Уход за изделием'): extra['care'].append(r); continue
        if key(r[0]) == key('Дополнительная информация'):
            p = [i for i, x in enumerate(re.split(r',\s*', r[2])) if re.search(r'(?i)упаков', x)]
            ru, uk = re.split(r',\s*', r[2]), re.split(r',\s*', r[3])
            if p and len(ru) == len(uk):
                extra['pack'].append(['', '', ', '.join(ru[i] for i in p), ', '.join(uk[i] for i in p)])
                ru, uk = [x for i, x in enumerate(ru) if i not in p], [x for i, x in enumerate(uk) if i not in p]
                if not ru: continue
                r[2], r[3] = ', '.join(ru), ', '.join(uk)
        p = CN.canon(CANON, CBASE, r[0], r[1], r[2])
        if p: r[0], r[1] = p
        else: r[0] = r[0].replace('\u0451', '\u0435').replace('\u0401', '\u0415')
        if pair(r[0], r[1]) in seen: continue
        r[2], r[3] = (re.sub(r'\b[\u0406I][\u041aK](\d{2})\b', r'IK\1', v) for v in (r[2], r[3]))   # IK08 typed in Cyrillic
        for i, w in ((2, ('более ', 'менее ')), (3, ('понад ', 'менше '))):   # "> 25": the admin form would store markup
            r[i] = re.sub(r'(^|,\s*)>\s*', lambda m: m[1] + w[0], re.sub(r'(^|,\s*)<\s*', lambda m: m[1] + w[1], r[i]))
        seen.add(pair(r[0], r[1])); out.append(r)
    if any(key(r[0]) == key('Система измерений') for r in out):            # the same fact twice ("Метрика" / "Метрическая")
        out[:] = [r for r in out if key(r[0]) != key('Размер измерений')]
    for r in out:                                    # "wkład EVA" of a tool set is its foam insert, not an insole (only clothing has insoles)
        if key(r[0]) == key('Материал стельки') and not M[c]['art'].upper().startswith(('HT5K', 'N_HT5K', 'N1_HT5K')): r[0], r[1] = 'Материал ложемента', 'Матеріал ложемента'
    out[:] = screwdriver(c, out, notes)
    for r in out:                                    # values the sources give wrong, fixed by article (attr_fix.tsv); "-" in both values drops the row
        f = AFIX.get((M[c]['art'], key(r[0])))
        if f: r[2], r[3] = f; notes.append('attr_fix: ' + r[0])
    out[:] = [r for r in out if AFIX.get((M[c]['art'], key(r[0]))) != ('-', '-')]
    for x in AADD.get(M[c]['art'], []):              # rows for cards without a source (attr_add.tsv), only when missing
        if not any(key(r[0]) == key(x[0]) for r in out): out.append(list(x)); notes.append('attr_add: ' + x[0])
    EXTRA[c] = extra
    return out, use, kit


def set_maker_attrs(e):
    """a set of several articles (N_/N1_ clothing): only the maker attributes equal on every part"""
    parts = [p[0].upper() for p in (e or {}).get('ru', {}).get('kit', [])]
    if e and e.get('sibling') and not all(p in ARTS and p.endswith('-' + e['own_size'].upper()) for p in parts): return [], [], []
    got = [maker_attrs(O.get(p)) for p in parts if p in O]
    if not got: return [], [], []
    same = [r for r in got[0][0] if all(r in g[0] for g in got[1:])]
    return same, got[0][1], []


def kit_of(c, rows, mkit, notes):
    """kit items RU/UK and their source; removes kit rows from the attributes"""
    e = eo(c)
    for r in rows:                                   # kit and purpose under names lib/kit_purpose.py does not know
        if key(r[0]) == key('Комплектующие'): r[0], r[1] = 'Комплектация', 'Комплектація'
        elif key(r[0]) == key('Предназначение'): r[0], r[1] = 'Назначение', 'Призначення'
    rest, akit, ause = KP.split_attrs(rows)
    t = (e or {}).get('ru', {}).get('kit') or []; tu = (e or {}).get('uk', {}).get('kit') or []
    if t and M[c].get('eopt_size') and not all(r[0].upper() in ARTS and r[0].upper().endswith('-' + M[c]['eopt_size'][1].upper()) for r in t):    # a sibling's table: every part must be one of our cards in this set's size
        notes.append('kit of the sibling set dropped, a part is not among our cards: ' + ', '.join(r[0] for r in t)); t = tu = []
    if t and len(t) == len(tu):
        it = lambda r: re.sub(r'\(\(+', '(', ws(r[2])) + (' - %s шт.' % r[3] if r[3] and r[3] != '1' or len(t) > 1 else '')
        kit = {'src': 'eopt table', '2': [it(r) for r in t], '3': [it(r) for r in tu]}
        # an attribute "Комплект: без аккумулятора" that the table contradicts goes (Vadym 2026-12-21)
        if akit and re.search(r'(?i)\bбез\b', akit[0]): notes.append('dropped kit attribute contradicting the eopt table: ' + akit[0])
    elif mkit: kit = {'src': 'maker', '2': KP.kit_items(mkit[0][0]), '3': KP.kit_items(mkit[0][1])}
    elif akit and not re.match(r'(?i)\s*без\b', akit[0]): kit = {'src': 'card', '2': KP.kit_items(akit[0]), '3': KP.kit_items(akit[1])}
    else: kit = {'src': '', '2': [], '3': []}
    if akit and re.match(r'(?i)\s*без\b', akit[0]) and kit['src'] != 'eopt table': rest.append(['Комплектация', 'Комплектація', akit[0], akit[1]]); notes.append('kit attribute "без ..." kept: ' + akit[0])
    return rest, kit, ause


SZ = r'''\b(?:xs|s|m|l|xl|xxl|\dxl|ph\d?|pz\d?|sl|tx?\d+|t\d+|h\d+|m\d+)\b|\d+(?:[.,/x\u00d7 -]*\d+)*\s*(?:mm|cm|m|kg|g|w|v|ah|nm|szt|el|"|''|\u2033|\u201d|cal)?'''
def series_key(c):
    m = M[c]; o = mk(c); base = re.sub(r'^(N\d*_)?(HT\d[A-Z]|00-).*', r'\1\2', m['art'])
    n = o['name'] if o and m['how'] != 'set' else re.sub(r'\([^()]*\)\s*$', '', plain(D[c]['name'].get('2') or D[c]['name'].get('3')))
    return base + '|' + re.sub(r'\s+', ' ', re.sub(SZ, ' ', n.lower())).strip(' ,.-')


def block_facts(c):
    """facts of one card for the writer: maker text (Polish page points + RU sheet), eopt RU text, shop text"""
    o = mk(c); e = eo(c); f = []
    if o:
        f.append('MAKER_PL: ' + ' / '.join(o['points'])[:1500])
        sh = (o['sheets'].get('ru') or [None])[0]
        if sh: f.append('MAKER_RU (machine translation, facts only): ' + ws(sh['text'] + ' / ' + ' / '.join(sh['points']))[:1200])
    elif M[c]['art'] in S: f.append('MAKER_SHOP_PL: ' + ' / '.join(S[M[c]['art']]['text'])[:1500])
    if e and 'ru' in e: f.append('EOPT_RU: ' + plain(e['ru']['desc'])[:1500])
    if not f: f.append('OLD_RU (the only source; also give its specs in ATTR): ' + plain(D[c]['desc'].get('2', ''))[:1500])
    return f


CATS = json.load(open(W + '/cats_ls.json'))
RESERVED = DONE | {l[4:].strip() for f in OPT.get('reserved', '').split(',') if f for l in open(f, encoding='utf-8') if l.startswith('### ')}


def name_words(c):
    n = html.unescape(D[c]['name'].get('2') or D[c]['name'].get('3', '')).lower().replace('\u0451', '\u0435')
    n = re.split(r'\bhoegert\b', re.sub(r'\([^()]*\)\s*$', '', n))[0]
    return {w[:4] for w in re.findall(r'[а-яa-z]{3,}', n) if w not in ('для', 'vde')}


def split_series(cs):
    """one maker line may hold different products (gas torch and gas soldering iron, single bits and bit sets): a card joins a group
    when its categories are the same, both or neither are sets ("набор"), and its name words overlap at least a third"""
    out = []
    for c in cs:
        w = name_words(c); cat = sorted(CATS.get(c, {})); st = 'набо' in w
        for g in out:
            u = name_words(g[0])
            if sorted(CATS.get(g[0], {})) == cat and ('набо' in u) == st and u and w and len(u & w) / len(u | w) >= .34: g.append(c); break
        else: out.append([c])
    return out


def main():
    cards, conflicts, notes_all = {}, [], collections.Counter()
    for c in IDS:
        notes = []; rows, use, mkit = merge(c, notes, conflicts); rows, kit, ause = kit_of(c, rows, mkit, notes)
        src = 'set' if M[c]['how'] == 'set' else 'maker' if mk(c) else 'shop' if M[c]['art'] in S else 'eopt' if eo(c) else 'none'
        cards[c] = dict(art=M[c]['art'], src=src, attrs=rows, kit=kit, use=[u for u in use] + ([list(ause)] if ause else []), series=series_key(c), notes=notes, extra=EXTRA.get(c, {'pack': [], 'care': []}),
                        alias={o: r[0] for o, r in ALIAS.get(c, []) if any(r is x for x in rows) and key(o) != key(r[0])})
        for n in notes: notes_all[n.split(':')[0]] += 1
    # series: cards of one maker line; DIFFER = attributes whose values differ inside the series
    G = collections.OrderedDict()
    for c in IDS: G.setdefault(cards[c]['series'], []).append(c)
    SER, L, GS = {}, [], []
    # S<n> numbers stay as the texts were written with them: a series key of the last build keeps its number, a new key gets the next free one
    # (numbering by position shifted every later series when one series disappeared, e.g. a card joining its size siblings)
    prev = json.load(open(B + '/cards.json')) if os.path.exists(B + '/cards.json') else {}
    PREV = {}
    for v in prev.values():
        if v.get('series') and v.get('sid'): PREV.setdefault(v['series'], re.sub(r'[a-z]$', '', v['sid']))
    if not prev and DONE: sys.exit('build/cards.json is missing but texts are answered: series numbers would move to other series; restore cards.json')
    # a number that ever had a text is never given again (a series that disappeared keeps its number in texts/*.tsv)
    nxt = max([int(x[1:]) for x in PREV.values()] + [int(re.sub(r'[a-z]$', '', x)[1:]) for x in DONE | RESERVED if re.match(r'^S\d+[a-z]?$', x)] + [0]) + 1
    PC, PS = collections.defaultdict(set), {}            # cards of each series of the last build, series of each card
    for pid, v in prev.items():
        if v.get('sid'): b = re.sub(r'[a-z]$', '', v['sid']); PC[b].add(pid); PS[pid] = b
    groups = []
    for i, (k, cs) in enumerate(G.items(), 1):
        if not PREV: groups.append(('S%d' % i, cs)); continue
        sid = PREV.get(k)
        if sid and len(PC[sid]) == 1 and any(c not in PC[sid] for c in cs):
            # the text of a one-card series names that card's numbers (HT1R444 "222 pieces"): a newcomer gets a series of its own
            old, new = [c for c in cs if c in PC[sid]], [c for c in cs if c not in PC[sid]]
            if old: groups.append((sid, old))
            own = {PS.get(c) for c in new}; o = own.pop() if len(own) == 1 else None
            if o and o != sid: groups.append((o, new))
            else: groups.append(('S%d' % nxt, new)); nxt += 1
        elif sid: groups.append((sid, cs))
        else: groups.append(('S%d' % nxt, cs)); nxt += 1
    for sid, cs in groups:
        parts = [cs] if sid in RESERVED else split_series(cs)
        GS += [(sid if len(parts) == 1 else sid + chr(97 + j), p) for j, p in enumerate(parts)]
    for sid, cs in GS:
        vals = collections.defaultdict(dict)
        for c in cs:
            cards[c]['sid'] = sid
            for r in cards[c]['attrs']:
                if key(r[0]) not in (key('Штрих-код'), key('Количество в упаковке'), key('Количество в упаковке, шт')): vals[r[0]][c] = r[2]
        same = [(n, v[cs[0]]) for n, v in vals.items() if len(v) == len(cs) and len(set(v.values())) == 1]
        differ = [n for n, v in vals.items() if len(set(v.values())) > 1 or len(v) < len(cs)]
        SER[sid] = dict(cards=cs, tokens=differ)
        c0 = cs[0]; o = mk(c0); u = [x[0] for c in cs for x in cards[c]['use']]; kit_need = not cards[c0]['kit']['src'] and len(cs) == 1
        b = ['### ' + sid, 'BRAND: HOEGERT', 'TYPE: ' + (o['name'] + ' / ' if o else '') + plain(D[c0]['name'].get('2', '')), 'CARDS: %d' % len(cs)]
        b += block_facts(c0)
        b.append('SAME: ' + '; '.join('%s: %s' % x for x in same))
        if differ and len(cs) > 1: b.append('DIFFER: ' + '; '.join('{%d} %s (%s)' % (j + 1, n, ', '.join(list(dict.fromkeys(vals[n].values()))[:4])) for j, n in enumerate(differ)))
        if u: b.append('USE: ' + '; '.join(dict.fromkeys(u)))
        b.append('KIT: ' + ('write it when the facts list the contents' if kit_need else 'given, do not write'))
        if cards[c0]['src'] == 'none': b.append('ATTR: yes')
        b.append('NAMES: ' + ' | '.join(plain(D[c]['name'].get('2', '')) for c in cs[:3]))
        if (ONLY is None or ONLY & set(cs)) and sid not in RESERVED: L.append('\n'.join(b))
    json.dump(cards, open(B + '/cards.json', 'w'), ensure_ascii=False, indent=0); json.dump(SER, open(B + '/series.json', 'w'), ensure_ascii=False)
    open(B + '/conflicts.tsv', 'w').write('pid\tarticle\tattribute\tours\tmaker\n' + ''.join('\t'.join(map(str, r)) + '\n' for r in conflicts))
    n = int(OPT.get('part', 25)); OFF = int(OPT.get('first', 1))
    for f in os.listdir(JOBS): os.remove(JOBS + '/' + f)
    for j in range(0, len(L), n): open(JOBS + '/part_%02d.txt' % (j // n + OFF), 'w').write('\n\n'.join(L[j:j + n]) + '\n')
    print(len(cards), 'cards,', len(SER), 'series,', len(conflicts), 'conflicts;', dict(collections.Counter(c['src'] for c in cards.values())), '; kit', dict(collections.Counter(c['kit']['src'] for c in cards.values())), dict(notes_all))


main()
