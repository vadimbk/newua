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


def site_pairs(s):
    """[[ru name, uk name, ru value, uk value]] of the supplier rows; the languages pair by position (checked on every card)"""
    ru, uk = s.get('ru', {}).get('chars', []), s['uk']['chars']
    if not ru:
        ru = uk
    out = []
    for i, (n, v) in enumerate(ru):
        un, uv = (uk[i][0], uk[i][1]) if i < len(uk) else (n, v)
        un, uvs = clean(un), clean(', '.join(uv))
        n = cyr(clean(n)); un = cyr(un)
        if any(low(x[0]) == low(n) for x in out):
            continue                       # the same row twice (once with Latin look-alikes): the first one stays
        out.append([n, UKNAME.get(n, UKFIX.get(un, un)), clean(', '.join(v)), UKFIX.get(uvs, uvs)])
    return out


def covered(old_name, old_val, rows):
    """the supplier row that carries the same fact as the old attribute, or None"""
    on, ov = low(old_name), low(old_val)
    base = re.sub(r'\s*(,\s*[^,]+|\([^)]*\))$', '', on)
    for r in rows:
        if low(r[0]) in SYN.get(on, set()) or low(r[0]) == base:
            return r
    if ov in YESNO:
        return None
    for r in rows:
        if nums(ov) and nums(ov) == nums(r[2]) and (len(nums(ov)) > 1 or float(nums(ov)[0]) >= 2):
            return r
        if not nums(ov) and len(ov) > 3 and ov == low(r[2]):
            return r
    return None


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
    for l in re.split(r'<br\s*/?>|</p>|</li>|\n', s, flags=re.I):
        t = clean(re.sub(r'<[^>]+>', ' ', l))
        m = re.match(r'^[-•*✔ ]*([А-ЯЁІЇЄҐA-Z][^:]{1,50}):\s*(\S.{0,120})$', t)
        if m and not re.search(r'[.!?]\s', m.group(2)):
            out.append((m.group(1).strip(), m.group(2).strip()))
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
            keep_old.append([name, val])
    # old text lines nothing covers -> attributes when RU and UK pair cleanly
    lr, lu = old_lines(c['old_desc'].get('2')), old_lines(c['old_desc'].get('3'))
    known = [r for r in attrs] + [[n, n, v, v] for n, v in keep_old]
    have = {low(x[0]) for x in known}
    rest = [(i, n, v) for i, (n, v) in enumerate(lr) if not covered(n, v, known) and not TEXT_ROW.match(low(n)) and not KIT_OLD.search(n)
            and not ruled_out(n, have) and low(n) not in have and not PROSE.match(n) and len(n) <= 45 and len(v) <= 80 and not re.search(r'[.!?]\s', n)]
    prose_lines = [n + ': ' + v for n, v in lr if PROSE.match(n)]
    for i, n, v in rest:
        if len(lr) == len(lu) and nums(v) == nums(lu[i][1]):
            nr, nu = RENAME.get(low(n), (n, lu[i][0]))
            if low(nr) not in {low(x[0]) for x in attrs}:
                attrs.append([nr, nu, v.rstrip('.'), lu[i][1].rstrip('.')])
        else:
            review.append((pid, c['codes'][0] if c['codes'] else '', 'old text line not paired', n + ': ' + v, ''))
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
    cards[pid] = {'codes': c['codes'], 'brand': c['brand'], 'name': c['name'], 'attrs': attrs, 'del': dele, 'keep_old': keep_old,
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
