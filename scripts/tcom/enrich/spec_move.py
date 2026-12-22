"""spec_move.py <dump.json> <out dir>: specification lines left in the descriptions of EMT cards ("Name: value" as a list item, a
paragraph or a <br> line) go out of the text; a line whose parameter the card already has is only removed, a new one becomes an
attribute (tcom_enrich.php applies the 3+ cards rule and the "Дополнительные характеристики" group).

RU and UK lines are paired by the digits of the value (same digits in the same order), else by position when both texts hold the
same number of lines. A RU line without its UK pair: the UK name and value come from the pairs already in the shop (dict.json), a value of digits and
units is carried over with RU unit words translated; the line leaves the RU text only (the UK text has it as prose or not at all).
Without a translation the line stays: review.tsv.
Kit and pack lines ("- 1 шт", "Количество в упаковке", bit sets of kitpart.tsv) are not specifications here; drop.tsv names never become
attributes; rename.tsv / syn.tsv as in build.py. "No data" values are only removed; a colour line that is not the colour of the card name is removed (copied text). A compound line ("A: x. B - y") is split in two.
A value that differs from the card's attribute, and a name repeated in one text (sections of one device), stay in the text: review.tsv.
Every text also gets tidy(): a sentence repeated in one paragraph once, numbered items renumbered when a numbered line was removed.
An emptied list and a heading left without lines ("Технические характеристики:") are removed.
Output: <out dir>/content.json (photos none, del_ids none), lines.tsv (pid, action, RU line, UK line), review.tsv."""
import html, json, os, re, sys, collections

DUMP, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
P = json.load(open(DUMP))
DASH = '\u2010\u2011\u2012\u2013\u2014\u2015\u2022\u00b7*-'
HEAD = re.compile(r'^(?:основные\s+|технические\s+|техничні\s+|основні\s+|технічні\s+)?(?:характеристики|параметры|параметри|специфікація|спецификация)\s*:?$', re.I)
NOTSPEC = re.compile(r'(бренд|производител|виробник|додатково|дополнительно|назначени|призначенн|оснащ|особенност|особливост|отличительн|відмінн|предназнач|призначен|функци|функці|поддерживает|підтримує|комплект|упаковк|упаковц|коробк|пакуванн|как |як |что |що |почему|чому|внимание|увага|примечан|примітк|важно|важливо|гаранти|в наличии|наявн|доставк|цена|ціна)', re.I)
KITQ = re.compile(r'^\s*\d+\s*(шт|пар|компл|pcs)', re.I)
NOVAL = re.compile(r'^(нет|ні|отсутству\w*|відсутн\w*|нет данных|даних немає|немає даних|-|н/д|no)$', re.I)
HERE = os.path.dirname(os.path.abspath(__file__))
tsv = lambda f: [l.rstrip('\n').split('\t') for l in open(os.path.join(HERE, f)) if l.strip() and not l.startswith('#')]
KITPART = {r[0].lower() for r in tsv('kitpart.tsv')}; DROP = {r[0].lower() for r in tsv('drop.tsv')}
RENAME = {r[0].lower(): (r[1], r[2]) for r in tsv('rename.tsv')}
SYN = collections.defaultdict(set)
for r in tsv('syn.tsv'): SYN[r[0].lower()].add(r[1].lower()); SYN[r[1].lower()].add(r[0].lower())

def plain(s):
    s = html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', s)))
    return re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()

def spec(t):
    t = re.sub(r'^\d{1,2}[.)]\s+', '', t.strip().lstrip(DASH + ' ').strip())
    m = re.match(r'^([^:]{2,45}):\s*(.+)$', t)
    if not m: return None
    n, v = m.group(1).strip(), m.group(2).strip().rstrip('.;,').strip()
    if not re.match(r'^[A-Za-zА-ЯЁІЇЄҐа-яёіїєґ]', n) or n.lower() in KITPART or n.lower() in DROP or '@' in n or n.count('(') != n.count(')'): return None
    if re.search(r'(насадк|торкс|головк|бит[аы]?\b)', n, re.I): return None   # bit sets of a kit
    if v.count('(') != v.count(')') or not v or len(v) > 70 or len(v.split()) > 10 or len(n.split()) > 6 or NOTSPEC.search(n) or KITQ.match(v): return None
    if re.search(r'[.!?]$', n) or n[0].islower() and len(n.split()) > 3: return None
    if not re.search(r'\d', v) and len(v.split()) > 3: return None
    return n[0].upper() + n[1:], v

def split2(n, v):
    m = re.match(r'^(.+?)\.\s+([А-ЯЁІЇЄҐA-Z][^:\u2013\u2014-]{1,30}?)\s*(?::|\s[\u2013\u2014-]\s)\s*(.+)$', v)
    if not m or not re.search(r'\d', m.group(1)): return [(n, v)]
    n2 = m.group(2).strip()
    if len(n2.split()) == 1 and len(n.split()) == 2: n2 = n2 + ' ' + n.split()[1]
    return [(n, m.group(1).strip()), (n2, m.group(3).strip().rstrip('.'))]

def units(d):
    """spec units of a description: (raw html piece to remove, name, value, kind)"""
    out = []
    for m in re.finditer(r'<li[^>]*>(.*?)</li>', d, re.S):
        s = spec(plain(m.group(1)))
        if s: out.append((m.group(0), s[0], s[1], 'li'))
    for m in re.finditer(r'<(p|div)[^>]*>(.*?)</\1>', d, re.S):
        inner = m.group(2)
        if re.search(r'<br\s*/?>|\n\s*\S', inner.strip()):
            for seg in re.split(r'<br\s*/?>|\n', inner):
                s = spec(plain(seg))
                if s and seg.strip(): out.append((seg, s[0], s[1], 'br'))
        else:
            s = spec(plain(inner))
            if s: out.append((m.group(0), s[0], s[1], 'p'))
    pos = {u[0]: d.find(u[0]) for u in out}
    return sorted(out, key=lambda u: pos[u[0]])

digits = lambda v: re.findall(r'\d+', v)
nk = lambda s: re.sub(r'[^a-zа-яіїєґё0-9]+', '', re.sub(r',\s*[^,]{1,12}$', '', html.unescape(s).lower()))

def same_meaning(a, b):
    """a position pair without digits is trusted only when the UK name is a known translation of the RU name"""
    if digits(a[2]): return True
    ref = NUK.get(nk(a[1]))
    return bool(ref) and any(nk(u)[:5] == nk(b[1])[:5] for u in ref)

def pair(R, U):
    if len(R) == len(U) and all(digits(a[2]) == digits(b[2]) and same_meaning(a, b) for a, b in zip(R, U)): return list(zip(R, U)), []
    used, out, lone = set(), [], []
    for a in R:
        ds = digits(a[2]); hit = None
        if ds:
            for j, b in enumerate(U):
                if j not in used and digits(b[2]) == ds: hit = j; break
        if hit is None and not ds and len(R) == len(U):
            j = R.index(a); b = U[j]
            if j not in used and not digits(b[2]) and same_meaning(a, b): hit = j
        if hit is None: lone.append(a)
        else: used.add(hit); out.append((a, U[hit]))
    return out, lone

def remove(d, pieces):
    for p in pieces:
        if p.startswith('<'): d = d.replace(p, '', 1)
        elif re.search(r'<br\s*/?>\s*' + re.escape(p) + '|' + re.escape(p) + r'\s*<br\s*/?>', d):
            d = re.sub(r'(<br\s*/?>\s*)?' + re.escape(p) + r'(\s*<br\s*/?>)?', lambda m: '<br>' if m.group(1) and m.group(2) else '', d, count=1)
        else: d = re.sub(r'\n?' + re.escape(p) + r'(?=\n|</p>|</div>)', '', d, count=1)   # a line of a paragraph split by new lines
    d = re.sub(r'<ul[^>]*>\s*</ul>', '', d); d = re.sub(r'<(p|div)[^>]*>\s*(<br\s*/?>\s*)*</\1>', '', d)
    # a heading of the specification block left with nothing under it
    for m in list(re.finditer(r'<(p|h\d|strong|b)[^>]*>(.*?)</\1>', d, re.S)):
        if HEAD.match(plain(m.group(2))):
            rest = d[m.end():]; nxt = re.match(r'\s*(<ul|<li|<table)', rest)
            if not nxt: d = d.replace(m.group(0), '', 1)
    return re.sub(r'\n{3,}', '\n\n', d).strip()

# RU -> UK of names and values already in the shop (oc_attribute_description, oc_product_attribute): dict.json next to the dump
DJ = json.load(open(os.path.join(os.path.dirname(DUMP), 'dict.json'))); NUK = collections.defaultdict(collections.Counter); VUK = collections.defaultdict(collections.Counter)
for rn, un in DJ['names']: NUK[nk(rn)][re.sub(r',\s*[^,]{1,12}$', '', html.unescape(un)).strip()] += 1
for rv, uv, n in DJ['values']: VUK[html.unescape(rv).strip().lower()][html.unescape(uv).strip()] += int(n)
UNITW = {'от': 'від', 'до': 'до', 'не более': 'не більше', 'не менее': 'не менше', 'более': 'більше', 'менее': 'менше', 'макс': 'макс', 'мин': 'мін', 'около': 'близько'}
UNITOK = re.compile(r'^(?:[\d\s.,:;/+\-~\u2013\u2014x\u00d7х*%()\u00b0\u2103]|мм|см|м|мкм|г|кг|Вт|кВт|В|кВ|мВ|А|мА|мАч|Ач|Гц|кГц|МГц|ГГц|Ом|кОм|МОм|л|мл|л/мин|об/мин|дБ|шт|С|C|F|K|бар|атм|Па|кПа|сек|с|мин|ч|LED|AWG|IP\d+|' + '|'.join(UNITW) + r')+$', re.I)
def uk_of(n, v):
    c = NUK.get(nk(n))
    if not c: return None
    un = c.most_common(1)[0][0]; vv = VUK.get(v.strip().lower())
    if vv: return un, vv.most_common(1)[0][0]
    if UNITOK.match(v):
        uv = v
        for a, b in sorted(UNITW.items(), key=lambda x: -len(x[0])): uv = re.sub(r'(?<![А-Яа-яЁё])' + a + r'(?![А-Яа-яЁё])', b, uv, flags=re.I)
        return un, uv
    return None

RUN = collections.defaultdict(collections.Counter); VRU = collections.defaultdict(collections.Counter)
for rn, un in DJ['names']: RUN[nk(un)][re.sub(r',\s*[^,]{1,12}$', '', html.unescape(rn)).strip()] += 1
for rv, uv, n in DJ['values']: VRU[html.unescape(uv).strip().lower()][html.unescape(rv).strip()] += int(n)
UKW = {'від': 'от', 'не більше': 'не более', 'не менше': 'не менее', 'більше': 'более', 'менше': 'менее', 'близько': 'около', 'мін': 'мин'}
UKKIT = re.compile(r'^(шестикутн|прямі|хрестоподібн|трилисник|трикутн|зірочк|шліц|спаннер|шестигран|torx|pentalobe|pozidriv|кругл|плоск|зіркоподібн|насадк|головк)', re.I)
def ru_of(n, v):
    c_ = RUN.get(nk(n))
    if not c_: return None
    rn = c_.most_common(1)[0][0]; vv = VRU.get(v.strip().lower())
    if vv: return rn, vv.most_common(1)[0][0]
    if re.fullmatch(r'[\d\s.,:;/+\-~x×х*%()°℃a-zA-Z]+|.*\d.*', v) and not re.search(r'[іїєґ]', v.lower()) and not re.search(r'\b(' + '|'.join(UKW) + r')\b', v, re.I) and not re.search(r'[а-яё]{4,}', v.lower()):
        return rn, v
    rv = v
    for a_, b_ in sorted(UKW.items(), key=lambda x: -len(x[0])): rv = re.sub(r'(?<![А-Яа-яЁёІіЇїЄєҐґ])' + a_ + r'(?![А-Яа-яЁёІіЇїЄєҐґ])', b_, rv, flags=re.I)
    if rv != v and not re.search(r'[іїєґ]', rv.lower()) and not re.search(r'[а-яё]{4,}', re.sub(r'\b(' + '|'.join(UKW.values()) + r')\b', '', rv.lower())): return rn, rv
    return None

# line translations reviewed by hand (AI Studio, 2026-12-22): <out dir>/tr.tsv  direction<TAB>source line<TAB>translated line
TR = {}
if os.path.exists(os.path.join(OUT, 'tr.tsv')):
    for l in open(os.path.join(OUT, 'tr.tsv')):
        f = l.rstrip('\n').split('\t')
        if len(f) == 3 and ':' in f[2]: TR[(f[0], f[1])] = tuple(x.strip() for x in f[2].split(':', 1))
UKNAME = {'Дозвіл': 'Роздільна здатність', 'Регульовану вихідну стабілізовану напругу': 'Регульована вихідна стабілізована напруга',
          'Регульований вихідний стабілізується струм': 'Регульований вихідний стабілізований струм', 'Щоб задати температуру пайки': 'Задання температури паяння',
          'Вигляд': 'Вид'}   # machine translated names of the UK texts

COLN = re.compile(r'^(цвет|колір|цвет корпуса|колір корпусу)$', re.I)
def colour_ok(v, name):
    w = [x for x in re.findall(r'[а-яёіїєґ]{4,}', v.lower())]
    return all(x[:5] in name.lower() for x in w) if w else True

def tidy(d, renum=False):
    """a sentence repeated inside one paragraph ("Упаковка: банка. Упаковка: банка.") once; numbered items 1, 2, 4 -> 1, 2, 3"""
    def dedup(m):
        ss = re.split(r'(?<=[.!?])\s+', m.group(2)); out = []
        for x in ss:
            if x.strip() and x.strip() not in [o.strip() for o in out]: out.append(x)
        return m.group(1) + ' '.join(out) + m.group(3)
    d = re.sub(r'Паковання:\s*([^.<]+)\.\s*Упаковка:\s*\1\.?', r'Упаковка: \1.', d)
    d = re.sub(r'(<p[^>]*>)([^<]*)(</p>)', dedup, d)
    k = [0]
    def ren(m):
        k[0] += 1; return m.group(1) + '%d. ' % k[0]
    if renum and len(re.findall(r'<(?:p|li)[^>]*>\s*\d{1,2}\.\s', d)) >= 2: d = re.sub(r'(<(?:p|li)[^>]*>\s*)\d{1,2}\.\s', ren, d)
    return d

ws = lambda x: re.sub(r'\s+', ' ', x).strip()
C, lines, review = {}, [], []; st = collections.Counter()
for pid, c in P.items():
    ru, uk = c['desc'].get('2', ''), c['desc'].get('3', '')
    dr, du = html.unescape(ru), html.unescape(uk)
    R, U = units(dr), units(du)
    rep = collections.Counter(nk(a[1]) for a in R)
    for a in [a for a in R if rep[nk(a[1])] > 1]: review.append((pid, 'the name repeats in the text (sections of one device), left in the text', a[1] + ': ' + a[2], '')); st['repeated name'] += 1
    R = [a for a in R if rep[nk(a[1])] == 1]
    pairs, lone = pair(R, U); paired_u = {b[0] for a, b in pairs}
    have = {nk(a[1]): (a[1], plain(a[3])) for a in c['attrs']}
    for k in list(have):
        for sy in SYN.get(have[k][0].lower().split(',')[0].strip(), ()): have.setdefault(nk(sy), have[k])
    rm_r, rm_u, add = [], [], []
    for a, b in pairs:
        st['pairs'] += 1
        if NOVAL.match(a[2]) or NOVAL.match(b[2]):
            st['no value, removed'] += 1; rm_r.append(a[0]); rm_u.append(b[0]); lines.append((pid, 'no value, removed', a[1] + ': ' + a[2], b[1] + ': ' + b[2])); continue
        if COLN.match(a[1]) and not colour_ok(a[2], c['name']):
            st['colour not in the name, removed'] += 1; rm_r.append(a[0]); rm_u.append(b[0]); lines.append((pid, 'colour not in the card name, removed', a[1] + ': ' + a[2], b[1] + ': ' + b[2])); continue
        ra, rb = split2(a[1], a[2]), split2(b[1], b[2])
        if len(ra) != len(rb): ra, rb = [(a[1], a[2])], [(b[1], b[2])]
        if len(ra) == 2:
            res = []
            for (n1, v1), (n2, v2) in zip(ra, rb):
                k = nk(n1); h = have.get(k)
                if h and not (digits(h[1]) == digits(v1) or plain(h[1]).lower() == v1.lower()): res = None; break
                res.append((n1, v1, n2, v2, h))
            if res is None:
                review.append((pid, 'value differs from the attribute, left in the text', a[1] + ': ' + a[2], '')); st['conflict, left'] += 1; continue
            for n1, v1, n2, v2, h in res:
                if not h:
                    rn = RENAME.get(n1.lower()); add.append([rn[0] if rn else n1, rn[1] if rn else n2, v1, v2]); have[nk(n1)] = (n1, v1); st['new attribute'] += 1
                else: st['covered'] += 1
            rm_r.append(a[0]); rm_u.append(b[0]); lines.append((pid, 'split', a[1] + ': ' + a[2], b[1] + ': ' + b[2])); continue
        k = nk(a[1]); rn0 = RENAME.get(a[1].lower())
        if k not in have and rn0 and nk(rn0[0]) in have: k = nk(rn0[0])
        if k not in have and nk(a[1]) == 'сечение' and c['name'].lower().startswith('термоусад'):
            dia = [v for kk, v in have.items() if 'диаметр' in kk and 'доусадк' in kk]
            if dia: k = next(kk for kk, v in have.items() if v == dia[0])
        if k in have:
            same = digits(have[k][1]) == digits(a[2]) or plain(have[k][1]).lower() == a[2].lower()
            if not same:
                review.append((pid, 'value differs from the attribute, left in the text', a[1] + ': ' + a[2], have[k][0] + ': ' + have[k][1])); st['conflict, left'] += 1; continue
            act = 'covered'
        else:
            act = 'new attribute'; rn = RENAME.get(a[1].lower()); add.append([rn[0] if rn else a[1], rn[1] if rn else b[1], a[2], b[2]]); have[k] = (a[1], a[2])
        st[act] += 1; rm_r.append(a[0]); rm_u.append(b[0]); lines.append((pid, act, a[1] + ': ' + a[2], b[1] + ': ' + b[2]))
    for a in lone:
        k = nk(a[1]); rn0 = RENAME.get(a[1].lower())
        if k not in have and rn0 and nk(rn0[0]) in have: k = nk(rn0[0])
        if k not in have and nk(a[1]) == 'сечение' and c['name'].lower().startswith('термоусад'):
            dk = [kk for kk in have if 'диаметр' in kk and 'доусадк' in kk]
            if dk: k = dk[0]
        h = have.get(k)
        if NOVAL.match(a[2]): rm_r.append(a[0]); st['no value, removed'] += 1; lines.append((pid, 'no value, removed (RU only)', a[1] + ': ' + a[2], '')); continue
        if h:
            if digits(h[1]) == digits(a[2]) or plain(h[1]).lower() == a[2].lower():
                rm_r.append(a[0]); st['covered'] += 1; lines.append((pid, 'covered (RU only)', a[1] + ': ' + a[2], '')); continue
            review.append((pid, 'value differs from the attribute, left in the text', a[1] + ': ' + a[2], h[0] + ': ' + h[1])); st['conflict, left'] += 1; continue
        if COLN.match(a[1]) and not colour_ok(a[2], c['name']):
            st['colour not in the name, removed'] += 1; rm_r.append(a[0]); lines.append((pid, 'colour not in the card name, removed (RU only)', a[1] + ': ' + a[2], '')); continue
        t = uk_of(a[1], a[2]) or TR.get(('ru', a[1] + ': ' + a[2]))
        if not t: st['no UK pair'] += 1; review.append((pid, 'line without UK pair and no translation, left in the text', a[1] + ': ' + a[2], '')); continue
        rn = RENAME.get(a[1].lower()); add.append([rn[0] if rn else a[1], rn[1] if rn else t[0], a[2], t[1]]); have[k] = (a[1], a[2])
        rm_r.append(a[0]); st['new attribute (UK from the dictionary)'] += 1; lines.append((pid, 'new attribute, UK from the dictionary', a[1] + ': ' + a[2], t[0] + ': ' + t[1]))
    # UK lines with no RU line (the RU one was prose or removed earlier): the same rules from the UK side
    haveu = {nk(a[2]): (a[2], plain(a[4])) for a in c['attrs']}
    repu = collections.Counter(nk(b[1]) for b in U); leftr = {nk(x[2].split(':')[0]) for x in review if x[0] == pid}
    for b in U:
        if b[0] in paired_u or UKKIT.match(b[1]) or repu[nk(b[1])] > 1: continue
        if NOVAL.match(b[2]): rm_u.append(b[0]); st['no value, removed (UK only)'] += 1; lines.append((pid, 'no value, removed (UK only)', '', b[1] + ': ' + b[2])); continue
        k = nk(b[1]); h = haveu.get(k)
        if COLN.match(b[1]):
            if h or any(COLN.match(a[1]) for a in c['attrs']): rm_u.append(b[0]); st['covered (UK only)'] += 1; lines.append((pid, 'colour, card has the attribute: removed (UK only)', '', b[1] + ': ' + b[2])); continue
        if h:
            if digits(h[1]) == digits(b[2]) or h[1].lower() == b[2].lower(): rm_u.append(b[0]); st['covered (UK only)'] += 1; lines.append((pid, 'covered (UK only)', '', b[1] + ': ' + b[2]))
            else: review.append((pid, 'UK line differs from the attribute, left in the text', '', b[1] + ': ' + b[2] + ' | ' + h[0] + ': ' + h[1])); st['conflict, left'] += 1
            continue
        t = ru_of(b[1], b[2]) or TR.get(('uk', b[1] + ': ' + b[2]))
        if t and nk(t[0]) in leftr: continue   # the RU line of the same parameter stays in the text (sections, conflict)
        if not t: review.append((pid, 'UK line without RU and no translation, left in the text', '', b[1] + ': ' + b[2])); st['no RU pair'] += 1; continue
        if COLN.match(t[0]) and not colour_ok(t[1], c['name']): rm_u.append(b[0]); st['colour not in the name, removed'] += 1; continue
        if nk(t[0]) in have: rm_u.append(b[0]); st['covered (UK only)'] += 1; lines.append((pid, 'covered by the RU name (UK only)', '', b[1] + ': ' + b[2])); continue
        if NOVAL.match(t[1]): rm_u.append(b[0]); st['no value, removed (UK only)'] += 1; continue
        add.append([t[0], UKNAME.get(b[1], b[1]), t[1], b[2]]); have[nk(t[0])] = t; rm_u.append(b[0]); st['new attribute (RU from the dictionary)'] += 1
        lines.append((pid, 'new attribute, RU from the dictionary', t[0] + ': ' + t[1], b[1] + ': ' + b[2]))
    if not rm_r and not rm_u:
        tr, tu = tidy(dr), tidy(du)
        if ws(tr) != ws(dr) or ws(tu) != ws(du): C[pid] = {'desc': {'2': tr, '3': tu}, 'attrs': [], 'del_ids': [], 'main': '', 'extra': []}; st['text tidied only'] += 1
        continue
    numr = any(re.match(r'^<(?:p|li)[^>]*>\s*\d{1,2}\.\s', x) for x in rm_r); numu = any(re.match(r'^<(?:p|li)[^>]*>\s*\d{1,2}\.\s', x) for x in rm_u)
    nr, nu = tidy(remove(dr, rm_r), numr), tidy(remove(du, rm_u), numu)
    if len(plain(nr)) < 40 or len(plain(nu)) < 40: st['text would be empty, skipped'] += 1; review.append((pid, 'text would be empty, card skipped', '', '')); continue
    def lt(v, uk):   # signs, not words: <= and >= become the one-character signs
        return re.sub(r'>\s*=', '\u2265', re.sub(r'<\s*=', '\u2264', v))
    def sp(v, ref=''):   # spacing of machine translated values: "0 ° С" -> "0°С", "мкв" -> "мкВ"
        v = re.sub(r'\s*°\s*([СCF])\b', r'°\1', v); v = re.sub(r'\bмкв\b', 'мкВ', v)
        v = re.sub(r'\s*\.\.\.\s*', '...', v); v = re.sub(r'([+\-])\s+(\d)', r'\1\2', v)
        v = re.sub(r'(\d), (\d)', lambda m_: m_.group(1) + ',' + m_.group(2) if (m_.group(1) + ',' + m_.group(2)) in ref else m_.group(0), v); return re.sub(r'\s{2,}', ' ', v).strip()
    add = [[r[0], r[1], sp(lt(r[2], False)), sp(lt(r[3], True), r[2])] for r in add]
    bad = [r for r in add if not all(str(x).strip() for x in r)]
    for r in bad: review.append((pid, 'empty name or value after parsing, attribute not written (line removed)', ' | '.join(map(str, r)), '')); st['empty field'] += 1
    add = [r for r in add if r not in bad]
    C[pid] = {'desc': {'2': nr, '3': nu}, 'attrs': add, 'del_ids': [], 'main': '', 'extra': []}; st['cards'] += 1
# one UK name for each RU name over the whole job, else tcom_enrich.php makes two attributes of one RU name
UKN = collections.defaultdict(collections.Counter)
for c_ in C.values():
    for r in c_['attrs']: UKN[r[0]][r[1]] += 1
UKFIX = [(r'^Питома потужність', 'Споживана потужність')]   # machine translations seen in the texts
AP = '\u2019'
for c_ in C.values():
    for r in c_['attrs']: r[0] = re.sub(r'^Тип разъёмов (\d)$', r'Тип разъёма \1', r[0])
UKN = collections.defaultdict(collections.Counter)
for c_ in C.values():
    for r in c_['attrs']: UKN[r[0]][re.sub(r"^Тип роз'ємів (\d)$", r"Тип роз'єму \1", r[1].replace(AP, "'"))] += 1
for c_ in C.values():
    for r in c_['attrs']:
        r[1] = UKN[r[0]].most_common(1)[0][0]
        for a_, b_ in UKFIX: r[1] = re.sub(a_, b_, r[1])
json.dump(C, open(os.path.join(OUT, 'content.json'), 'w'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'lines.tsv'), 'w').write(''.join('\t'.join(map(str, r)) + '\n' for r in lines))
open(os.path.join(OUT, 'review.tsv'), 'w').write(''.join('\t'.join(map(str, r)) + '\n' for r in review))
print(dict(st))
