#!/usr/bin/env python3
"""build.py <work dir> <out dir> [pids file]
Grand Instrument (upc GI-) card content from facts.json (facts.py), no DB writes, no LLM:
  attributes  = the supplier characteristics (grandinstrument.ua, RU and UK paired by position) + the old attributes they do not cover
                + "name: value" lines and two-cell table rows of the old texts that nothing covers (RU and UK paired by position);
                purpose, kit and features rows of the supplier go to the text, never to the attributes
  del         = old attribute ids covered by a supplier row (same value, or the same meaning by syn.tsv: the supplier value wins)
  kit         = supplier kit table (name with code, quantity) by language; else the supplier "Комплектация" row; else the old kit attribute
  use         = supplier "Назначение" values (tags) -> one sentence written by the LLM together with the text
  photos      = supplier gallery + toptul.com + feed pictures, minus copies of the main photo and of each other (imgsim); main photo stays
  series      = cards whose name differs only in numbers share one LLM text; jobs.json = one job per series with all facts
Out: <out>/cards.json (pid -> attrs, del, kit, use, photos, series), <out>/jobs.json, <out>/review.tsv (lines not paired, conflicts)."""
import html, json, os, re, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'unit_enrich'))
from imgsim import sig, sim
from fetch_img import fname

W, OUT = sys.argv[1:3]
PIDS = set(open(sys.argv[3]).read().split()) if len(sys.argv) > 3 else None
HERE = os.path.dirname(os.path.abspath(__file__))
IMG_ROOT = '/var/www/ls.radio-shop.com.ua/html/image/'
os.makedirs(OUT, exist_ok=True)
F = json.load(open(os.path.join(W, 'facts.json')))
IMGS = json.load(open(os.path.join(W, 'images_ls_0.json')))   # main photo and gallery of every GI card before the job

TEXT_ROW = re.compile(r'^(назначение|применение|область применения|сфера применения)|^(комплектация|комплект поставки|в комплекте|особенности|преимущества|важно|примечание)$', re.I)
KIT_OLD = re.compile(r'комплект|в наборе|кейс в комплекте', re.I)
YESNO = {'да', 'нет', 'так', 'ні', 'есть', 'є', 'yes', 'no'}


LAT = str.maketrans('ABCEHKMOPTXaceopxy', 'АВСЕНКМОРТХасеорху')
CYR = str.maketrans('АВСЕНКМОРТХасеорху', 'ABCEHKMOPTXaceopxy')


def cyr(s):
    """look-alike letters of a word go to its script (supplier names mix them: "Bыxoднoe нaпpяжeниe", "Tуpe-C"): a letter without a
    twin decides (ы, д, н -> Cyrillic; y? no: T, p, e have twins, so "Tуpe" -> majority), else the majority of letters"""
    LT, CT = set('ABCEHKMOPTXaceopxy'), set('АВСЕНКМОРТХасеорху')
    def fix(w):
        cyr_l = [ch for ch in w if ch.isalpha() and not ch.isascii()]; lat_l = [ch for ch in w if ch.isalpha() and ch.isascii()]
        if not cyr_l or not lat_l:
            return w
        if any(ch not in CT for ch in cyr_l):
            return w.translate(LAT)
        if any(ch not in LT for ch in lat_l):
            return w.translate(CYR)
        return w.translate(LAT) if len(cyr_l) > len(lat_l) else w.translate(CYR)
    return re.sub(r'[^\s,;:()/]+', lambda m: fix(m.group(0)), s)


def clean(s):
    s = html.unescape(html.unescape(s or '')).replace('\xa0', ' ').replace('\u200b', '')
    s = re.sub(r'(\d)\s+"', r'\1"', s)                        # 1/2 " -> 1/2"
    return re.sub(r'\s+', ' ', s).strip(' ;,')


def nums(s):
    return tuple(x.rstrip('0').rstrip('.') if '.' in x else x for x in re.findall(r'\d+(?:\.\d+)?', clean(s).replace(',', '.')))


def low(s):
    return clean(s).lower().replace('ё', 'е')


# syn.tsv: old attribute name (RU) -> supplier name (RU) meaning the same, learned from equal values (facts) and read by hand
SYN = collections.defaultdict(set)
for l in open(os.path.join(HERE, 'syn.tsv'), encoding='utf-8'):
    if l.startswith('#') or not l.strip():
        continue
    a, b = l.rstrip('\n').split('\t')[:2]
    SYN[low(a)].add(low(b))


# name_rules.tsv: old attribute / old text line name -> drop, optionally only when the card has a given supplier row
RULES = collections.defaultdict(list)
for l in open(os.path.join(HERE, 'name_rules.tsv'), encoding='utf-8'):
    if l.startswith('#') or not l.strip():
        continue
    c = (l.rstrip('\n').split('\t') + ['', '', ''])[:4]
    RULES[low(c[0])].append((c[1], {low(x) for x in c[2].split(',') if x.strip()}))


def ruled_out(name, have):
    for act, cond in RULES.get(low(name), []):
        if act == 'drop' and (not cond or any(h == c or (c.endswith('*') and h.startswith(c[:-1])) for c in cond for h in have)):
            return True
    return False


# a selling sentence in the value of an old text line ("... - оптимально подобраны для ...", "что позволяет ...")
SELL = re.compile(r'(?=.{60})(.*\b(что|позволя|удобн|обеспечива|оптимальн|подходит для|для экономии|для защиты|для длительн|для надежн|для создания|для легкого|для высокой|легко чистится|сохраняет|надежно фиксир|которы[йе]|для долговечн))', re.I)


CARS = {'audi', 'skoda', 'seat', 'volkswagen', 'vw', 'bmw', 'mercedes', 'mercedes-benz', 'opel', 'ford', 'renault', 'peugeot', 'citroen', 'toyota',
        'nissan', 'honda', 'mazda', 'hyundai', 'kia', 'fiat', 'volvo', 'porsche', 'mini', 'land rover', 'jaguar', 'chevrolet', 'mitsubishi'}


# old text lines whose "name" is a selling point, not a characteristic: they go to the text facts
PROSE = re.compile(r'^(удобств|универсальн|прост|эргоном|компактн|модель|отделка|надежн|надёжн|преимуществ|важно|примечание|три режима|\d+ шт)', re.I)


RENAME = {}
for l in open(os.path.join(HERE, 'rename.tsv'), encoding='utf-8'):
    if not l.startswith('#') and l.count('\t') >= 2:
        a, b, c = l.rstrip('\n').split('\t')[:3]; RENAME[low(a)] = (b, c)
UKNAME = {}
for l in open(os.path.join(HERE, 'uk_names.tsv'), encoding='utf-8'):
    if not l.startswith('#') and '\t' in l:
        a, b = l.rstrip('\n').split('\t')[:2]; UKNAME[a] = b
UKFIX = {}
for l in open(os.path.join(HERE, 'uk_fix.tsv'), encoding='utf-8'):
    if not l.startswith('#') and '\t' in l:
        a, b = l.rstrip('\n').split('\t')[:2]; UKFIX[a] = b


# brands.tsv: vendor slug of the supplier page -> manufacturer name (new cards only for these brands)
BRANDS = {}
for l in open(os.path.join(HERE, 'brands.tsv'), encoding='utf-8'):
    if not l.startswith('#') and '\t' in l:
        a, b = l.rstrip('\n').split('\t')[:2]; BRANDS[a] = b


# ru_from_uk.tsv: UK name or value of a supplier page without a RU version -> RU
RU_FROM_UK = {}
for l in open(os.path.join(HERE, 'ru_from_uk.tsv'), encoding='utf-8'):
    if not l.startswith('#') and '\t' in l:
        a, b = l.rstrip('\n').split('\t')[:2]; RU_FROM_UK[a] = b


# old_uk.tsv: RU name or value of an old text line without a UK line -> UK (AI Studio, read by hand)
OLD_UK = {}
for l in open(os.path.join(HERE, 'old_uk.tsv'), encoding='utf-8'):
    if not l.startswith('#') and '\t' in l:
        a, b = l.rstrip('\n').split('\t')[:2]; OLD_UK[a] = b
# attribute name pairs of the DB (attr_names.php): RU name -> the UK name of the most used pair
DBNAME = {}   # RU name -> UK name
if os.path.exists(os.path.join(W, 'attr_names.json')):
    for ru, uk in json.load(open(os.path.join(W, 'attr_names.json'))):
        DBNAME.setdefault(low(ru), uk)


# known characteristic names (lower case) for splitting inline lists: DB attributes, supplier rows, rename.tsv, syn.tsv
nk = lambda x: re.sub(r'\s*/\s*', '/', low(x))
NAMES = {nk(x) for x in set(DBNAME) | set(RENAME) | set(SYN) | {low(u) for u in DBNAME.values()}
         | {low(n) for f in F.values() if 'site' in f for lg in ('ru', 'uk') for n, _ in f['site'].get(lg, {}).get('chars', [])}} - {''}


def site_pairs(s):
    """[[ru name, uk name, ru value, uk value]] of the supplier rows; the languages pair by position (checked on every card)"""
    ru, uk = s.get('ru', {}).get('chars', []), s['uk']['chars']
    if not ru:                                  # no RU page at the supplier (902484): RU from ru_from_uk.tsv (AI Studio)
        ru = [[RU_FROM_UK.get(clean(n), n), [RU_FROM_UK.get(clean(x), x) for x in v]] for n, v in uk]
    out = []
    for i, (n, v) in enumerate(ru):
        un, uv = (uk[i][0], uk[i][1]) if i < len(uk) else (n, v)
        un, uvs = clean(un), clean(', '.join(uv))
        n = cyr(clean(n)); un = cyr(un)
        if any(low(x[0]) == low(n) for x in out):
            continue                       # the same row twice (once with Latin look-alikes): the first one stays
        out.append([n, UKNAME.get(n, UKFIX.get(un, un)), clean(', '.join(v)), UKFIX.get(uvs, uvs)])
    return out


def covered(old_name, old_val, rows, unit_base=False):
    """the supplier row that carries the same fact as the old attribute, or None;
    unit_base: also a supplier name with a unit or a note ("Вес, кг" covers an old text line "Вес")"""
    on, ov = low(old_name), low(old_val)
    base = re.sub(r'\s*(,\s*[^,]+|\([^)]*\))$', '', on)
    for r in rows:
        if low(r[0]) in SYN.get(on, set()) or low(r[0]) == base or (unit_base and re.sub(r'\s*(,\s*[^,]+|\([^)]*\))$', '', low(r[0])) == base):
            return r
    if ov in YESNO:
        return None
    for r in rows:
        if nums(ov) and nums(ov) == nums(r[2]) and (len(nums(ov)) > 1 or float(nums(ov)[0]) >= 2):
            return r
        if not nums(ov) and len(ov) > 3 and ov == low(r[2]):
            return r
    return None


def same_old(n, v, keep):
    """an old attribute the card keeps carries the line already: same name without the unit, same numbers ("Диаметр сопла, мм" = "1.3")"""
    b = lambda x: re.sub(r'\s*(,\s*[^,]+|\([^)]*\))$', '', low(x))
    return any(b(k) == b(n) and nums(kv) == nums(v) for k, kv in keep)


def inline(t):
    """a line with 4+ "name: value" pairs in a row ("Тип: HVLP Объем бачка: 600 мл ...") -> one line per pair. A pair starts where the
    words before a colon are a known name (NAMES: DB attributes, supplier rows, old text lines), else the shortest capitalised run"""
    if len(re.findall(r'\S:\s', t)) < 4 or KIT_OLD.search(t[:40]) or re.match(r'(в набор|набор включает|в комплект)', low(t)):
        return [t]                                     # a kit list ("В набор ... входят: головка: 33 зубца | ...") is not a list of characteristics
    t = re.sub(r'^.*?\bХарактеристики:\s*', '', t)
    cuts, pos = [], [m.start() for m in re.finditer(r':\s', t)]
    for i, c in enumerate(pos):
        lo = cuts[-1][1] + 2 if cuts else 0
        words = list(re.finditer(r'\S+', t[lo:c]))
        best = None
        for k in range(len(words) - 1, -1, -1):
            nm = t[lo + words[k].start():c].strip(' ;,')
            if nk(nm) in NAMES or nk(re.sub(r'\s*(,\s*[^,]+|\([^)]*\))$', '', nm)) in NAMES:
                best = lo + words[k].start()
        if best is None:
            for k in range(len(words) - 1, -1, -1):
                if words[k].group(0)[0].isupper():
                    best = lo + words[k].start(); break
        if best is not None:
            cuts.append((best, c))
    if len(cuts) < 4:
        return [t]
    out, i = [], 0
    while i < len(cuts):
        b, c = cuts[i]; j = i + 1
        while j < len(cuts) and not t[c + 1:cuts[j][0]].strip(' ;,'):
            j += 1                                     # "Время ... отключения: На выбор: 5 / 20": the value holds a colon
        end = cuts[j][0] if j < len(cuts) else len(t)
        out.append(t[b:c].strip(' ;,') + ': ' + t[c + 1:end].strip(' ;,'))
        i = j
    return out


def old_lines(desc):
    """"name: value" pairs of an old text: list items, paragraphs and two-cell table rows, in order"""
    s = html.unescape(html.unescape(desc or ''))
    out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S | re.I):
        c = [clean(re.sub(r'<[^>]+>', ' ', x)) for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S | re.I)]
        c = [x for x in c if x]
        if len(c) == 2 and len(c[0]) <= 60:
            out.append((c[0].rstrip(':'), c[1]))
    s = re.sub(r'<table.*?</table>', ' ', s, flags=re.S | re.I)
    L = [t for t in (clean(re.sub(r'<[^>]+>', ' ', l)) for l in re.split(r'<br\s*/?>|</p>|</li>|</div>|</h\d>|\n', s, flags=re.I)) if t]
    L = [x for t in L for x in inline(t)]
    i, split = 0, -9
    one = lambda t: re.match(r'^[-•*✔ ]*([А-ЯЁІЇЄҐA-Z][^:]{1,50}):\s*(\S.{0,200})$', t)
    head = lambda t: re.match(r'^[-•*✔ ]*[А-ЯЁІЇЄҐA-Z][^:]{1,50}:$', t)
    while i < len(L):
        t = L[i]
        m = one(t)
        if m and not re.search(r'[.!?]\s', m.group(2)) and (len(m.group(2)) <= 80 or low(m.group(1)) in DBNAME or low(m.group(1)) in SYN):
            out.append((m.group(1).strip(), m.group(2).strip()))   # a long value only under a known attribute name (else a selling line)
        elif head(t) and i + 1 < len(L) and not L[i + 1].endswith(':') and len(L[i + 1]) <= 200 and not one(L[i + 1]) \
                and (i + 2 >= len(L) or head(L[i + 2]) or one(L[i + 2]) or split == i - 2):
            # "Name:" and a one-line value on the next line (spray guns); a heading over a list ("Особенности:" + items) is not one
            out.append((t.rstrip(':').lstrip('-•*✔ ').strip(), L[i + 1].rstrip('.')))
            split = i; i += 1
        i += 1
    return out


def align(lr, lu):
    """RU line index -> UK line index: the best order-keeping match by the text of name and value (UK text may lack or add lines);
    lines with numbers match only lines with the same numbers"""
    import difflib
    def sc(a, b):
        if nums(a[1]) != nums(b[1]):
            return -1
        return difflib.SequenceMatcher(None, low(a[0] + ' ' + a[1]), low(b[0] + ' ' + b[1])).ratio() - 0.35
    n, k = len(lr), len(lu)
    if n == k and all(nums(a[1]) == nums(b[1]) for a, b in zip(lr, lu)):
        return {i: i for i in range(n)}          # the same lines in both texts: by position
    D = [[0.0] * (k + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(k - 1, -1, -1):
            D[i][j] = max(D[i + 1][j], D[i][j + 1], sc(lr[i], lu[j]) + D[i + 1][j + 1])
    out, i, j = {}, 0, 0
    while i < n and j < k:
        s = sc(lr[i], lu[j])
        if s > 0 and abs(D[i][j] - (s + D[i + 1][j + 1])) < 1e-9:
            out[i] = j; i += 1; j += 1
        elif D[i][j] == D[i + 1][j]:
            i += 1
        else:
            j += 1
    return out


def gallery(pid, c):
    have = [IMG_ROOT + x for x in [IMGS['main'].get(pid, '')] + IMGS['gallery'].get(pid, []) if x]
    cand = []
    if 'site' in c:   # uploads of 2021 on grandinstrument.ua carry the shop watermark (checked on contact sheets 2026-12-22): skipped
        cand += [fname(os.path.join(W, 'gi/img_site'), u) for u in c['site']['uk']['photos']
                 if not re.search(r'/([0-9a-f]{8})[0-9a-f]*\.\w+$', u) or int(re.search(r'/([0-9a-f]{8})[0-9a-f]*\.\w+$', u).group(1), 16) >= 1640995200]
    for p in c.get('toptul', []):
        cand += [fname(os.path.join(W, 'toptul/img'), u) for u in p['photos']]
    if 'feed' in c:
        cand += [fname(os.path.join(W, 'gi/img_feed'), u) for u in c['feed']['pictures']]
    keep, sigs = [], [g for g in (sig(x) for x in have if os.path.exists(x)) if g]
    for f in dict.fromkeys(cand):
        if not os.path.exists(f):
            continue
        g = sig(f)
        if not g or g[0] < 300 or g[1] < 300:
            continue
        if any(sim(g, h) > 0.65 for h in sigs):   # 0.65: same view with a badge or another display reading (contact sheets 2026-12-22)
            continue
        sigs.append(g); keep.append(f)
    return keep


def series_key(c):
    n = html.unescape(c['name'].get('2', '')).lower()
    for a in c['codes']:
        n = n.replace(a.lower(), ' ')
    n = re.sub(r'\d+(?:[.,/x×*-]\d+)*', '#', n)
    return c['brand'] + '|' + re.sub(r'\s+', ' ', n).strip()


# REUSE_PHOTOS=1: keep the gallery of the previous cards.json in <out> (the photo comparison takes minutes, rules do not change it)
PREV = json.load(open(os.path.join(OUT, 'cards.json'))) if os.environ.get('REUSE_PHOTOS') and os.path.exists(os.path.join(OUT, 'cards.json')) else {}
cards, review, jobs = {}, [], collections.defaultdict(list)
for pid, c in F.items():
    if PIDS and pid not in PIDS:
        continue
    code0 = c['codes'][0] if c['codes'] else ''
    vend = c['site']['uk']['vendor'][0] if 'site' in c and c['site']['uk'].get('vendor') else ''
    maker = BRANDS.get(vend, '')
    if c.get('new') and not maker:                    # a new product: only with a supplier page of a known brand
        review.append((pid, code0, 'new product not created', 'no supplier page' if 'site' not in c else 'brand ' + (vend or 'none') + ' not in brands.tsv', ''))
        continue
    if c.get('new'):
        c = dict(c, brand=maker)                      # the series of a new product goes by the shop manufacturer, as the existing cards
    if not c.get('new') and maker and maker != c['brand']:
        review.append((pid, code0, 'manufacturer', c['brand'], maker + ' on the supplier page'))
    rows = site_pairs(c['site']) if 'site' in c else []
    attrs, text_rows = [], []
    for r in rows:
        (text_rows if TEXT_ROW.match(low(r[0])) else attrs).append(r)
    old_ru = {}
    for a in c['old_attrs']:
        old_ru.setdefault(a[0], {})[str(a[1])] = (a[2], a[3])
    dele, keep_old, kit_old = [], [], None
    for aid, v in old_ru.items():
        if '2' not in v:
            continue
        name, val = v['2']
        if KIT_OLD.search(name):
            kit_old = (val, v.get('3', v['2'])[1]); dele.append(aid); continue
        if RULES.get(low(name)) and ruled_out(name, {low(x[0]) for x in attrs}):
            dele.append(aid); continue                     # a name rule decides first ("Назначение инструмента" = wrong "Компрессор")
        if TEXT_ROW.match(low(name)):
            text_rows.append([name, name, val, v.get('3', v['2'])[1]]); dele.append(aid); continue
        r = covered(name, val, attrs)
        if not r and ruled_out(name, {low(x[0]) for x in attrs} | {low(n) for a2, v2 in old_ru.items() if a2 != aid and '2' in v2 for n in [v2['2'][0]]}):
            dele.append(aid); continue
        if r:
            dele.append(aid)
            if nums(val) and nums(r[2]) and nums(val) != nums(r[2]):
                review.append((pid, c['codes'][0] if c['codes'] else '', 'conflict, supplier wins', name + ' = ' + val, r[0] + ' = ' + r[2]))
        else:
            if c.get('new'):                              # nothing to keep on a card that does not exist: write it, UK required
                un = v['3'][0] if '3' in v else OLD_UK.get(name, UKNAME.get(name, DBNAME.get(low(name))))
                uv = v['3'][1] if '3' in v else (val if not re.search(r'[А-Яа-яЁёІіЇїЄєҐґ]', val) else OLD_UK.get(val))
                if un and uv:                             # UK of a feed param: the GI dictionaries (new.php), else old_uk.tsv / DB pairs
                    attrs.append([name, un, val, uv])
                else:
                    review.append((pid, code0, 'new product: feed param without UK', name + ' = ' + val, ''))
                continue
            keep_old.append([name, val])
    # old text lines nothing covers -> attributes when RU and UK pair cleanly
    lr, lu = old_lines(c['old_desc'].get('2')), old_lines(c['old_desc'].get('3'))
    sup = list(attrs)
    known = [r for r in attrs] + [[n, n, v, v] for n, v in keep_old]
    have = {low(x[0]) for x in known}
    rest = [(i, n, v) for i, (n, v) in enumerate(lr) if not covered(n, v, known) and not covered(n, v, sup, True) and not same_old(n, v, keep_old) and not SELL.search(v) and not TEXT_ROW.match(low(n)) and not KIT_OLD.search(n)
            and not ruled_out(n, have) and low(n) not in have and not PROSE.match(n) and len(n) <= 45 and not re.search(r'[.!?]\s', n)]
    prose_lines = [n + ': ' + v for n, v in lr if PROSE.match(n)]
    AL = align(lr, lu) if (rest or lr) else {}
    # replaceable nozzles: the supplier names one, the old text the whole list (Vadym 2026-12-22 "форсунки списком"): the list wins
    for i, (n, v) in enumerate(lr):
        sr = next((r for r in attrs if low(r[0]).startswith('сменные форсунки')), None)
        if not sr or not low(n).startswith('сменные форсунки') or not nums(sr[2]) or len(nums(v)) <= len(nums(sr[2])) \
                or not set(nums(sr[2])) <= set(nums(v)):
            continue
        u = lu[AL[i]][1] if i in AL else (v if not re.search(r'[А-Яа-яЁёІіЇїЄєҐґ]', v) else OLD_UK.get(v))
        if not u or nums(u) != nums(v):
            review.append((pid, code0, 'nozzle list without UK', n + ': ' + v, '')); continue
        lst = ', '.join(sorted(dict.fromkeys(x.replace(',', '.') for x in re.findall(r'\d+(?:[.,]\d+)?', v)), key=float)) + ' мм'   # "0,5,0,8,1,0" / "1.0.1.3" / "1.2-1.5" -> "0.5, 0.8, 1.0 мм"
        sr[2] = sr[3] = lst
        break
    cars = []                                          # "Audi: A1, A3", "Skoda: Fabia" lines -> one row "Марки автомобилей" (the DB pair)
    for i, n, v in rest:
        nr = RENAME.get(low(n), (n,))[0]
        if nr == '-' or low(nr) in {low(x[0]) for x in attrs}:
            continue                                   # rename.tsv "-": not a characteristic (a selling line, a list of models)
        u = lu[AL[i]] if i in AL else None
        if u:
            un, uv = (RENAME[low(n)][1] if low(n) in RENAME else u[0]), u[1]
        else:                                          # no UK line: old_uk.tsv (AI Studio), the name may come from a known attribute pair
            un = RENAME[low(n)][1] if low(n) in RENAME else OLD_UK.get(n, UKNAME.get(nr, DBNAME.get(low(nr))))
            uv = v if not re.search(r'[А-Яа-яЁёІіЇїЄєҐґ]', v) else OLD_UK.get(v)
        un, uv = UKFIX.get(un, un), UKFIX.get(uv, uv)
        if not un or not uv:
            review.append((pid, c['codes'][0] if c['codes'] else '', 'old text line without UK', n + ': ' + v, ''))
            continue
        if low(n) in CARS:
            cars.append((n, v.rstrip('.'), uv.rstrip('.'))); continue
        attrs.append([nr, un, v.rstrip('.'), uv.rstrip('.')])
    if cars and 'марки автомобилей' not in {low(x[0]) for x in attrs}:
        attrs.append(['Марки автомобилей', 'Марки автомобілів', ', '.join('%s (%s)' % (n, v) for n, v, _ in cars), ', '.join('%s (%s)' % (n, u) for n, _, u in cars)])
    ur = [r for r in text_rows if re.match(r'(назначение|применение|область|сфера)', low(r[0]))]
    dd = lambda xs: ', '.join(dict.fromkeys(y.strip() for x in xs for y in re.split(r'[,|]', x) if y.strip()))
    use = [dd(r[2] for r in ur), dd(r[3] for r in ur)] if ur else None
    feats = [[r[2], r[3]] for r in text_rows if low(r[0]) in ('особенности', 'преимущества', 'важно', 'примечание')] + [[x, ''] for x in prose_lines]
    kit = None
    if 'site' in c and c['site']['uk']['kit']:
        ku = c['site']['uk']['kit']; kr = c['site'].get('ru', {}).get('kit') or ku
        fx = lambda t: re.sub(r'(\d)м (?=[A-Z]{3,5}\d)', r'\1мм ', clean(t))      # supplier typo "17м KABA1617"
        kit = [['%s - %s' % (fx(a[0]), clean(a[1])) for a in kr], ['%s - %s' % (fx(a[0]), clean(a[1])) for a in ku]]
    else:
        row = next(([r[2], r[3]] for r in text_rows if re.match(r'(комплект|в комплекте)', low(r[0]))), None) or (list(kit_old) if kit_old else None)
        if row:
            kit = [[clean(x) for x in row[0].split(',') if clean(x)], [clean(x) for x in row[1].split(',') if clean(x)]]
    for a in attrs:                                    # "<85% RH": "<" before a letter or digit is taken for a tag by the DB write (empty value)
        a[2], a[3] = re.sub(r'<(?=\S)', '< ', a[2]), re.sub(r'<(?=\S)', '< ', a[3])
        if low(a[0]).startswith('сменные форсунки') and nums(a[2]) and nums(a[2]) == nums(a[3]):   # one form: "1.3, 1.4, 1.8 мм"
            a[2] = a[3] = ', '.join(sorted(dict.fromkeys(x.replace(',', '.') for x in re.findall(r'\d+(?:[.,]\d+)?', a[2])), key=float)) + ' мм'
    cards[pid] = {'codes': c['codes'], 'brand': c['brand'], 'new': 1 if c.get('new') else 0, 'name': c['name'], 'attrs': attrs, 'del': dele, 'keep_old': keep_old,
                  'kit': kit, 'use': use, 'features': feats,
                  'photos': PREV[pid]['photos'] if pid in PREV else [os.path.relpath(f, W) for f in gallery(pid, c)],
                  'series': series_key(c)}
    jobs[series_key(c)].append(pid)

json.dump(cards, open(os.path.join(OUT, 'cards.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(jobs, open(os.path.join(OUT, 'series.json'), 'w'), ensure_ascii=False, indent=1)
with open(os.path.join(OUT, 'review.tsv'), 'w') as g:
    for r in review:
        g.write('\t'.join(r) + '\n')
st = collections.Counter()
for v in cards.values():
    st['cards'] += 1; st['attr rows'] += len(v['attrs']); st['old deleted'] += len(v['del']); st['old kept'] += len(v['keep_old'])
    st['kit'] += bool(v['kit']); st['use'] += bool(v['use']); st['photos'] += len(v['photos'])
print(dict(st), 'series', len(jobs), 'review lines', len(review))
