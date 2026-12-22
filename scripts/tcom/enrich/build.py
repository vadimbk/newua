#!/usr/bin/env python3
"""build.py <work dir> <out dir> [pids file]: content plan of Tcom cards (upc EMT-) from facts.json (facts.py). No DB writes, no LLM.

Attributes: the card keeps its attributes (the supplier table went into them on 2026-12-20, normalised by attr_map.tsv);
  added are only facts that no attribute carries yet: supplier table rows, "name: value" / "name - value" lines of the supplier
  text and of our own text (RU and UK lines paired by an order-keeping match). Kit and purpose rows leave the attributes (del).
Text: our text minus the lines that the attributes now carry (only those, so nothing is lost), minus "Характеристики:" headings,
  tables and the kit section; a card whose prose is then under 400 characters in RU or UK gets an LLM job (one per series, jobs.json).
Kit: supplier kit list (RU and UK of the same length), else the old kit attribute or our own kit section. Purpose: supplier or old
  purpose row, else the LLM may write the sentence from the facts (use tags). Photos: photos.json (cleaned pairs, photos.py pick).
Out: <out>/cards.json, series.json, jobs.json, review.tsv."""
import html, json, os, re, sys, collections, difflib

W, OUT = sys.argv[1:3]
PIDS = set(open(sys.argv[3]).read().split()) if len(sys.argv) > 3 else None
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
F = json.load(open(os.path.join(W, 'facts.json')))
IDS = json.load(open(os.path.join(W, 'attr_ids.json')))
DBNAME = {}
for ru, uk in json.load(open(os.path.join(W, 'attr_names.json'))):
    DBNAME.setdefault(ru.lower().replace('\u0451', '\u0435'), uk)


def clean(s):
    s = html.unescape(html.unescape(s or '')).replace('\xa0', ' ').replace('\u200b', '')
    s = re.sub(r'(\d)\s+"', r'\1"', s)
    return re.sub(r'\s+', ' ', s).strip(' ;,')


def nums(s):
    return tuple(x.rstrip('0').rstrip('.') if '.' in x else x for x in re.findall(r'\d+(?:\.\d+)?', clean(s).replace(',', '.')))


low = lambda s: clean(s).lower().replace('\u0451', '\u0435')
base = lambda s: re.sub(r'\s*(,\s*[^,]+|\([^)]*\))$', '', low(s))


def tsv(name, n):
    p = os.path.join(HERE, name)
    if not os.path.exists(p): return []
    return [(l.rstrip('\n').split('\t') + [''] * n)[:n] for l in open(p, encoding='utf-8') if l.strip() and not l.startswith('#')]


AMAP = {}                                   # supplier RU name -> our attribute (id or "new:RU|UK"), scripts/tcom/attr_map.tsv
for n, t, k, u in tsv('../attr_map.tsv', 4)[1:]:
    if t.isdigit() and t in IDS: AMAP[low(n)] = tuple(IDS[t])
    elif t.startswith('new:') and '|' in t: AMAP[low(n)] = tuple(t[4:].split('|', 1))
SYN = collections.defaultdict(set)          # syn.tsv: RU name of a line -> RU name of an attribute with the same meaning (read by hand)
for a, b in tsv('syn.tsv', 2): SYN[low(a)].add(low(b)); SYN[low(b)].add(low(a))
DROP = {low(a) for a, in tsv('drop.tsv', 1)}  # drop.tsv: line names that are not characteristics (read by hand)
RENAME = {low(a): (b, c) for a, b, c in tsv('rename.tsv', 3)}
KITPART = {low(a) for a, in tsv('kitpart.tsv', 1)}
PAIRN = re.compile(r'^(тип )?раз[ъь][её]ма? [12]$')     # connector 1/2 rows: 2026-12-20 merged them into "Разъемы" / "Тип разъемов"

KITN = re.compile(r'^(комплектац|комплект постав|в комплект|комплект|состав набора|в наборе)', re.I)
USEN = re.compile(r'^(назначение|применение|область применения|сфера применения|предназначение|функциональное назначение|применение [\w ]+)$', re.I)
SPECHEAD = re.compile(r'^(технические |основные |технічні |основні )?(характеристики|параметры|параметри|спецификация|специфікація)\b[^.!?]{0,90}:?$', re.I)
LINE = re.compile(r'^[-\u00b7\u2022*\u2714 ]*([A-ZА-ЯЁІЇЄҐ][^:]{1,45}?)\s*(?::|\s[-\u2013\u2014]\s)\s*(\S.{0,150})$')
RATIO = re.compile(r'\d\s*$')                 # "Коэффициент усадки 3:1" is one value, not a name "... 3" and a value "1"
NOVAL = re.compile(r'^(нет|ні|отсутству\w*|відсутн\w*|нет данных|-|н/д|no)$', re.I)
NOTATTR = re.compile(r'^(бренд|торговая марка|марка|производитель|виробник|страна|артикул|код|модель|гарантия)$', re.I)
PACKN = re.compile(r'^(тип упаковки|упаковка|количество в упаковке|в упаковке|количество в коробке|в коробке|фасовка)', re.I)
COLOURN = re.compile(r'^цвет$', re.I)
UNITS = {'мм': r'мм|mm', 'см': r'см|cm', 'м': r'(?<![а-яa-z])м(?![а-яa-z])|метр', 'г': r'(?<![а-яa-z])г(?![а-яa-z])|грам', 'кг': r'кг|kg',
         'в': r'(?<![а-яa-z])в(?![а-яa-z])|v\b', 'вт': r'вт|w\b', 'а': r'(?<![а-яa-z])а(?![а-яa-z])|a\b', 'шт': r'шт'}


def unit_clash(name, val):
    """the unit of the name ("Внешний диаметр, мм") is not the unit written in the value ("18,5 см")"""
    m = re.search(r',\s*([а-яa-z]+)\.?$', low(name))
    if not m or m.group(1) not in UNITS: return False
    v = low(val)
    others = [u for u in UNITS if u != m.group(1) and re.search(UNITS[u], v) and not re.search(UNITS[m.group(1)], v)]
    return bool(others) and not (m.group(1) == 'мм' and re.search(UNITS['мм'], v))


GENERIC = {'тип', 'типа', 'вид', 'для', 'общая', 'общий', 'максимальн', 'минимальн', 'номинальн', 'рабочая', 'рабочий', 'рабоче', 'количество',
           'наличие', 'функция', 'режим', 'диапаз', 'значение', 'измерение', 'измерения', 'тестирование'}


def stems(n):
    return {w[:6] for w in re.findall(r'[а-яa-z]{4,}', base(n)) if w not in GENERIC and w[:6] not in {g[:6] for g in GENERIC}}


def covered(n, v, rows):
    """a row of the card that carries the same fact: same name (or its synonym, or the attr_map name), a name with the same key word
    ("Воздушный поток" = "Объем воздушного потока": the attribute wins), or the same numbers / text"""
    on, ov = low(n), low(v)
    names = {on, base(n)} | SYN.get(on, set()) | SYN.get(base(n), set()) | ({low(AMAP[on][0])} if on in AMAP else set())
    for r in rows:
        if low(r[0]) in names or base(r[0]) in names:
            return r
    st = stems(n)
    for r in rows:
        if st and st & stems(r[0]) and nums(v) == nums(r[2]):
            return r
    if ov in ('да', 'нет', 'есть', 'так', 'ні', 'є'):
        return None
    for r in rows:
        if nums(ov) and nums(ov) == nums(r[2]) and (len(nums(ov)) > 1 or float(nums(ov)[0]) >= 2):
            return r
        if not nums(ov) and len(ov) > 3 and ov == low(r[2]):
            return r
    return None


def blocks(desc):
    """an HTML text -> list of (kind, html, plain): kind p = text block, li = list item, h = heading, t = table"""
    s = html.unescape(desc or '')
    s = re.sub(r'(?is)<table.*?</table>', lambda m: '\n<<T>>' + m.group(0).replace('\n', ' ') + '\n', s)
    s = re.sub(r'(?i)<br\s*/?>', '\n', s)
    s = re.sub(r'(?i)</?(p|div|ul|ol|h\d)[^>]*>', '\n', s)
    s = re.sub(r'(?i)<li[^>]*>', '\n<<L>>', s); s = re.sub(r'(?i)</li>', '\n', s)
    out = []
    for l in s.split('\n'):
        l = l.strip()
        if not l: continue
        if l.startswith('<<T>>'): out.append(('t', l[5:], '')); continue
        k = 'li' if l.startswith('<<L>>') else 'p'
        l = l.replace('<<L>>', '').strip()
        if l: out.append((k, l, clean(re.sub(r'<[^>]+>', ' ', l))))
    return out


def lines_of(bl):
    """(index of block, name, value) of the spec-like blocks; table rows too"""
    out = []
    for i, (k, h, t) in enumerate(bl):
        if k == 't':
            for tr in re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', h):
                c = [clean(re.sub(r'<[^>]+>', ' ', x)) for x in re.findall(r'(?is)<t[dh][^>]*>(.*?)</t[dh]>', tr)]
                c = [x for x in c if x]
                if len(c) == 2 and len(c[0]) <= 60: out.append((i, c[0].rstrip(':'), c[1]))
            continue
        m = LINE.match(t)
        if m and RATIO.search(m.group(1)) and re.match(r'\d', m.group(2)): m = None
        if m and not re.search(r'[.!?]\s', m.group(2)) and not re.search(r'[.!?]\s', m.group(1)) and len(m.group(2)) <= 120:
            out.append((i, m.group(1).strip(), m.group(2).strip().rstrip('.;')))
    return out


def text_lines(t):
    """name: value lines of a plain supplier text (one per line)"""
    return [(None, m.group(1).strip(), m.group(2).strip().rstrip('.;')) for l in (t or '').split('\n') for m in [LINE.match(clean(l))]
            if m and not (RATIO.search(m.group(1)) and re.match(r'\d', m.group(2))) and not re.search(r'[.!?]\s', m.group(2)) and len(m.group(2)) <= 120]


def align(lr, lu):
    def sc(a, b):
        if nums(a[2]) != nums(b[2]): return -1
        return difflib.SequenceMatcher(None, low(a[1] + ' ' + a[2]), low(b[1] + ' ' + b[2])).ratio() - 0.35
    n, k = len(lr), len(lu)
    if n == k and all(nums(a[2]) == nums(b[2]) for a, b in zip(lr, lu)):
        return {i: i for i in range(n)}
    D = [[0.0] * (k + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(k - 1, -1, -1):
            D[i][j] = max(D[i + 1][j], D[i][j + 1], sc(lr[i], lu[j]) + D[i + 1][j + 1])
    out, i, j = {}, 0, 0
    while i < n and j < k:
        s = sc(lr[i], lu[j])
        if s > 0 and abs(D[i][j] - (s + D[i + 1][j + 1])) < 1e-9: out[i] = j; i += 1; j += 1
        elif D[i][j] == D[i + 1][j]: i += 1
        else: j += 1
    return out


def name_pair(nr, nu):
    if low(nr) in RENAME: return RENAME[low(nr)]
    if low(nr) in AMAP: return AMAP[low(nr)]
    if low(nr) in DBNAME: return nr, DBNAME[low(nr)]
    return nr, nu


def kit_section(bl):
    """index range of our own kit section (heading + list items below it) and its items"""
    for i, (k, h, t) in enumerate(bl):
        if KITN.match(low(t)) and (t.rstrip().endswith(':') or len(t) < 40):
            j = i + 1; items = []
            while j < len(bl) and bl[j][0] == 'li': items.append(bl[j][2].rstrip('.;')); j += 1
            if items: return (i, j), items
            m = re.match(r'^[^:]+:\s*(.+)$', t)
            if m: return (i, i + 1), [x.strip(' .') for x in re.split(r'[;,](?![^()]*\))', m.group(1)) if x.strip(' .')]
    return None, []


def rebuild(bl, drop):
    """HTML of the blocks that stay: paragraphs <p>, runs of list items <ul>; empty headings over removed lists go too"""
    keep = [b for i, b in enumerate(bl) if i not in drop]
    out, ul = [], []
    for k, h, t in keep:
        if k == 'li': ul.append('<li>%s</li>' % h); continue
        if ul: out.append('<ul>%s</ul>' % ''.join(ul)); ul = []
        if k == 't': out.append(h)
        else: out.append('<p>%s</p>' % h)
    if ul: out.append('<ul>%s</ul>' % ''.join(ul))
    s = ''.join(out)
    s = re.sub(r'<p>([^<]{0,60}):</p>(?!<ul>)', '', s)                 # "Особенности:" with nothing under it
    return s


def prose_len(bl, drop):
    return sum(len(t) for i, (k, h, t) in enumerate(bl) if i not in drop and k in ('p', 'li'))


def series_key(c):
    n = html.unescape(c['name'].get('2', '')).lower()
    n = re.sub(r'\d+(?:[.,/x\u00d7*-]\d+)*', '#', n)
    n = re.sub(r'\b(ч[её]рн|бел|красн|син|зел[её]н|ж[её]лт|сер(?!ии)|прозрачн|оранжев|фиолетов|коричнев|голуб|розов|золот|серебрист|бежев)[а-яё]*\b', '~', n)
    return c['brand'] + '|' + re.sub(r'\s+', ' ', n).strip()


cards, review, jobs = {}, [], collections.defaultdict(list)
st = collections.Counter()
for pid, c in F.items():
    if PIDS and pid not in PIDS: continue
    code = c['codes'][0]
    old = collections.defaultdict(dict)
    for aid, lg, n, v in c['old_attrs']: old[aid][lg] = (clean(n), clean(v))
    rows, dele, kit, use = [], [], None, None
    for aid, v in old.items():
        if 2 not in v: continue
        n, val = v[2]; uval = v.get(3, v[2])[1]
        if KITN.match(low(n)): kit = kit or [[x.strip() for x in re.split(r'[;,]', val) if x.strip()], [x.strip() for x in re.split(r'[;,]', uval) if x.strip()]]; dele.append(aid); continue
        if USEN.match(low(n)): use = use or [val, uval]; dele.append(aid); continue
        rows.append([n, v.get(3, v[2])[0], val, uval])
    known = list(rows); add = []; pack = []; kitparts = []
    # candidates: supplier table, supplier text lines, our text lines
    cand = []
    s = c.get('site')
    if s:
        for (nr, vr), (nu, vu) in zip(s['ru']['chars'], s['uk']['chars']):
            cand.append(('table', nr, nu, clean('; '.join(vr)), clean('; '.join(vu))))
        lr, lu = text_lines(s['ru'].get('text')), text_lines(s['uk'].get('text'))
        al = align(lr, lu)
        for i, x in enumerate(lr):
            y = lu[al[i]] if i in al else None
            cand.append(('supplier text', x[1], y[1] if y else '', x[2], y[2] if y else ''))
    blr, blu = blocks(c['old_desc'].get('2')), blocks(c['old_desc'].get('3'))
    olr, olu = lines_of(blr), lines_of(blu)
    al = align(olr, olu)
    for i, x in enumerate(olr):
        y = olu[al[i]] if i in al else None
        cand.append(('our text', x[1], y[1] if y else '', x[2], y[2] if y else ''))
    for src, nr, nu, vr, vu in cand:
        if not nr or not vr or low(nr) in DROP or SPECHEAD.match(low(nr)): continue
        if KITN.match(low(nr)):
            if not kit and vu: kit = [[x.strip() for x in re.split(r'[;,](?![^()]*\))', vr) if x.strip()], [x.strip() for x in re.split(r'[;,](?![^()]*\))', vu) if x.strip()]]
            continue
        if USEN.match(low(nr)):
            if not use and vu: use = [vr, vu]
            continue
        if NOVAL.match(low(vr)) or NOTATTR.match(low(nr)): continue
        if PACKN.match(low(nr)):
            if vu: pack.append([nr + ': ' + vr, (nu or nr) + ': ' + vu])
            continue
        cv = covered(nr, vr, known)
        if cv:
            if nums(vr) and nums(cv[2]) and nums(vr) != nums(cv[2]) and src != 'table':
                review.append((pid, code, 'value differs from the attribute, attribute kept', src, '%s: %s | %s: %s' % (nr, vr, cv[0], cv[2])))
            continue
        if unit_clash(nr, vr):
            review.append((pid, code, 'unit of the name differs from the value, left out', src, nr + ': ' + vr)); continue
        if COLOURN.match(low(nr)) and not any(w[:4] in low(c['name'].get('2', '')) for w in re.findall(r'[а-яё]{4,}', low(vr))):
            review.append((pid, code, 'colour not in the card name, left out', src, nr + ': ' + vr)); continue
        if PAIRN.match(low(nr)) and any(re.match(r'^(тип )?раз[ъь][её]м(ы|ов)', low(r[0])) for r in known): continue
        if re.match(r'^\d+\s*(шт|пар[аы]?|компл\w*|ед|комплект\w*)\.?$', low(vr)) and not re.search(r'количеств|кол-во|число', low(nr)):
            if vu: kitparts.append([nr + ' - ' + vr, (nu or nr) + ' - ' + vu])      # "Измерительные щупы - 1 пара": an item of the kit
            continue
        if low(vr) in low(nr) and len(vr) > 3: continue                             # "ВЧ переходник UHF мама (розетка): UHF мама (розетка)"
        if low(nr) in KITPART:
            if vu: kitparts.append([nr + ': ' + vr, (nu or nr) + ': ' + vu])
            continue
        if not nu or not vu or re.search(r'[ыэъё]', low(nu + ' ' + vu)):
            review.append((pid, code, 'line without UK pair, left in the text', src, nr + ': ' + vr)); continue
        pn = name_pair(nr, nu)
        cv = covered(pn[0], vr, known) if low(pn[0]) != low(nr) else None
        if cv:                                          # the DB name of the line is an attribute the card has: the attribute stays
            if nums(vr) != nums(cv[2]): review.append((pid, code, 'value differs from the attribute, attribute kept', src, '%s: %s | %s: %s' % (nr, vr, cv[0], cv[2])))
            continue
        um = re.search(r',\s*([^,\s]+)$', pn[0])
        if um:                                          # "Внешний диаметр, мм" = "6,7 мм" -> "6,7"
            u = re.escape(um.group(1))
            vr = re.sub(r'\s*' + u + r'\.?$', '', vr) if re.search(r'\d\s*' + u + r'\.?$', vr) else vr
            vu = re.sub(r'\s*' + u + r'\.?$', '', vu) if re.search(r'\d\s*' + u + r'\.?$', vu) else vu
        sg = lambda x: re.sub(r'<(?=\S)', '< ', re.sub(r'<\s*=\s*', '\u2264', re.sub(r'>\s*=\s*', '\u2265', x)))
        r = [pn[0], pn[1], sg(vr), sg(vu)]
        add.append(r + [src]); known.append(r)
    # lines of our text that the attributes now carry -> out of the text
    drop_r, drop_u = set(), set()
    NOTUK = re.compile(r'^(бренд|торгова марка|марка|виробник|країна|артикул|код|модель)$', re.I)
    for i, n, v in olr:
        if i is not None and (covered(n, v, known) or SPECHEAD.match(low(n)) or NOTATTR.match(low(n))): drop_r.add(i)
    for i, n, v in olu:
        if i is not None and (covered(n, v, [[r[1], r[1], r[3], r[3]] for r in known] + known) or NOTUK.match(low(n)) or NOTATTR.match(low(n))): drop_u.add(i)
    for bl, dr in ((blr, drop_r), (blu, drop_u)):
        for i, (k, h, t) in enumerate(bl):
            if k == 't' and all(covered(n, v, known) for j, n, v in lines_of([bl[i]])) and lines_of([bl[i]]): dr.add(i)
            if SPECHEAD.match(low(t)): dr.add(i)
    kr, ir = kit_section(blr); ku, iu = kit_section(blu)
    if kr and ku and len(ir) == len(iu):
        drop_r |= set(range(*kr)); drop_u |= set(range(*ku))
        kit = kit or [ir, iu]
    if s and s.get('kit_text') and s['kit_text'][1]:
        kit = [s['kit_text'][0], s['kit_text'][1]] if not kit or len(s['kit_text'][0]) > len(kit[0]) else kit
    elif s and s.get('kit_text') and not kit:
        review.append((pid, code, 'supplier kit without UK list', '', '; '.join(s['kit_text'][0])))
    if kitparts:
        kit = [(kit[0] if kit else []) + [x[0] for x in kitparts], (kit[1] if kit else []) + [x[1] for x in kitparts]]
    if kit:                                             # one item once ("Измерительные щупы - 1 пара" from the list and from a line)
        keep = [i for i, x in enumerate(kit[0]) if low(x) not in {low(y) for y in kit[0][:i]}]
        kit = [[kit[0][i] for i in keep], [kit[1][i] for i in keep if i < len(kit[1])]]
    body = [rebuild(blr, drop_r), rebuild(blu, drop_u)]
    pl = [prose_len(blr, drop_r), prose_len(blu, drop_u)]
    llm = min(pl) < 400 or not body[0] or not body[1]
    cards[pid] = {'code': code, 'brand': c['brand'], 'name': c['name'], 'new': c.get('new', 0), 'add': add, 'del': dele, 'kit': kit, 'use': use, 'pack': pack[:2],
                  'body': body, 'prose': pl, 'llm': int(llm), 'photos': c.get('photos', []), 'series': series_key(c)}
    if llm: jobs[series_key(c)].append(pid)
    st['cards'] += 1; st['attr rows added'] += len(add); st['cards with added rows'] += bool(add); st['kit/purpose attrs removed'] += len(dele)
    st['kit'] += bool(kit); st['use'] += bool(use); st['llm text'] += llm; st['text lines removed RU'] += len(drop_r); st['photos'] += len(c.get('photos', []))
    for r in add: st['added from ' + r[4]] += 1

json.dump(cards, open(os.path.join(OUT, 'cards.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(jobs, open(os.path.join(OUT, 'series.json'), 'w'), ensure_ascii=False, indent=1)
with open(os.path.join(OUT, 'review.tsv'), 'w') as g:
    for r in review: g.write('\t'.join(r) + '\n')
names = collections.Counter(r[0] for v in cards.values() for r in v['add'])
with open(os.path.join(OUT, 'added_names.tsv'), 'w') as g:
    for n, k in names.most_common(): g.write('%s\t%d\n' % (n, k))
print(dict(st), 'series with llm', len(jobs), 'review', len(review))
