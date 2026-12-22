#!/usr/bin/env python3
"""content.py <work dir> [--ids=pid,..]: build/cards.json + build/series.json + build/texts/*.tsv (writer answers, rules_text.txt) + build/photos.json
-> build/content.json for hoegert_db.php: pid -> {desc {2, 3}, attrs [[RU name, UK name, ru, uk]], main, gallery}.
Text = <p>R1</p><p>R2 + size sentence</p>, then the purpose (paragraph) and the kit (list) under their headings (lib/kit_purpose.py).
Checks by script: every series answered, {CODE} once, tokens known, no wrong-language letters, no < > &; problems are printed, the card is left out."""
import collections, glob, html, json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lib'))
import kit_purpose as KP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canon as CN
CANON, CBASE = CN.load(sys.argv[1] + '/dict/all_pairs.tsv')
CN_fix = lambda n: (CN.canon(CANON, CBASE, n, '', '') or (n,))[0]   # a token name as the attribute is named after canon
W = sys.argv[1]; B = W + '/build'; OPT = {a[2:].split('=')[0]: a.split('=', 1)[1] if '=' in a else '1' for a in sys.argv[2:] if a[:2] == '--'}
C = json.load(open(B + '/cards.json')); SER = json.load(open(B + '/series.json')); PH = json.load(open(B + '/photos.json')) if os.path.exists(B + '/photos.json') else {}
D = json.load(open(W + '/dump_ls_1.json'))
T = {}
for f in sorted(glob.glob(B + '/texts/*.tsv')):
    for l in open(f, encoding='utf-8'):
        x = l.rstrip('\n').split('\t')
        if re.fullmatch(r'S\d+[a-z]?', x[0]) and len(x) == 12: T[x[0]] = x
IDS = OPT['ids'].split(',') if 'ids' in OPT else list(C)
# the tokens {n} of a size sentence mean the DIFFER list of the job the text was written from, not the series of a later build
TOK = {}
USED_JOBS = [f for f in sorted(glob.glob(B + '/jobs*/part_*.txt')) if not (re.search(r'/jobs/part_(\d+)', f) and int(re.search(r'/jobs/part_(\d+)', f)[1]) > 30)]   # jobs/part_31+ were replaced by jobs2
for f in USED_JOBS:
    for blk in open(f, encoding='utf-8').read().split('### ')[1:]:
        sid = blk.split('\n', 1)[0].strip(); m = re.search(r'^DIFFER: (.*)$', blk, re.M); names = []
        if m:
            for it in re.split(r'; (?=\{\d+\} )', m[1]):
                names.append(re.sub(r'^\{\d+\} ', '', it))          # the name and its sample values: matched by prefix in fill()
        TOK.setdefault(sid, names)
def art(c):
    m = re.search(r'\(+([^()]+)\)\s*$', html.unescape(D[c]['name'].get('3') or D[c]['name'].get('2', '')))
    return m[1].strip() if m else C[c]['art']                     # names cut at 255 characters lose the bracket
RU_BAD, UK_BAD = re.compile(r'[іїєґІЇЄҐ]'), re.compile(r'[ыэъёЫЭЪЁ]')
st = collections.Counter(); bad = []; out = {}


def value(v, name):
    """bare value of a token; the unit of the name is added by the writer"""
    return v


def fill(t, attrs, toks, lang):
    if t in ('-', ''): return ''
    for k in sorted(set(re.findall(r'\{(\d+)\}', t))):
        raw = CN.norm(toks[int(k) - 1]) if int(k) <= len(toks) else ''
        hit = [a for a in attrs if raw and (raw.startswith(CN.norm(a[0])) or raw.startswith(CN.norm(CN_fix(a[0]))))]
        if not hit and raw.startswith(CN.norm('Длина, мм')) and any(CN.norm(a[0]) == CN.norm('Вид') and a[2] == 'Отвертки' for a in attrs):
            # a screwdriver's "Длина, мм" equal to its blade was the blade length (build.py screwdriver()): "PZ2, 100 mm" is the blade
            hit = [a for a in attrs if CN.norm(a[0]) == CN.norm('Длина стержня, мм')]
        if not hit:                                 # an old name merged into another row by build.py (cards.json alias): "Длина, мм" -> "Длина L, мм"
            al = sorted((o for o in C[CUR[0]].get('alias', {}) if raw and raw.startswith(CN.norm(o))), key=lambda o: -len(CN.norm(o)))
            if al: hit = [a for a in attrs if a[0] == C[CUR[0]]['alias'][al[0]]]
        a = max(hit, key=lambda a: len(CN.norm(a[0]))) if hit else None   # the longest name the item starts with
        v = a[2 if lang == '2' else 3] if a else ''
        if not v or len(v) > 90:
            st['size sentence dropped'] += 1
            if os.environ.get('DROP_LOG'): open(os.environ['DROP_LOG'], 'a').write('%s\t%s\t%s\n' % (CUR[0], toks[int(k) - 1] if int(k) <= len(toks) else '', v[:60]))
            return ''
        t = t.replace('{%s}' % k, v)
    return t


def extra_blocks(x, l):
    """pack quantity and packaging, care: paragraphs under their headings after the kit (Vadym 2026-12-22: not attributes, text)"""
    i = 2 if l == '2' else 3; up = lambda s: s[:1].upper() + s[1:]; out = ''
    def one(r):
        n, v = r[i - 2], r[i].strip()
        if re.match(r'(?i)количество в упаковке|кількість в упаковці', n): return ('В упаковке: ' if l == '2' else 'В упаковці: ') + v + (' шт' if re.fullmatch(r'[\d\s.,-]+', v) else '')
        return n + ': ' + v if n else up(v)
    pk = [one(r) for r in x.get('pack', [])]
    if pk: out += '\n<h2>%s</h2>\n<p>%s</p>' % ({'2': 'Упаковка', '3': 'Пакування'}[l], html.escape('. '.join(up(s).rstrip('.') for s in pk) + '.', quote=False))
    cr = [r[i] for r in x.get('care', [])]
    if cr: out += '\n<h2>%s</h2>\n<p>%s</p>' % ({'2': 'Уход за изделием', '3': 'Догляд за виробом'}[l], html.escape(up('; '.join(cr)).rstrip('.') + '.', quote=False))
    return out


CUR = ['']
for c in IDS:
    CUR[0] = c
    k = C[c]; sid = k.get('sid'); x = T.get(sid)
    if not x: bad.append((c, sid, 'no text')); continue
    _, r1, r2, rs, u1, u2, us, rp, up, rk, ukit, at = x
    e = []
    if r1.count('{CODE}') != 1 or u1.count('{CODE}') != 1: e.append('{CODE}')
    if any(RU_BAD.search(s) for s in (r1, r2, rs, rp, rk)): e.append('Ukrainian letters in RU')
    if any(UK_BAD.search(s) for s in (u1, u2, us, up, ukit)): e.append('Russian letters in UK')
    if re.search(r'[<>&]', '\t'.join(x)): e.append('< > &')
    if e: bad.append((c, sid, ', '.join(e))); continue
    attrs = [list(a) for a in k['attrs']]
    if at not in ('-', ''):                       # specs the writer took out of the old text (cards without a source)
        have = {KP.clean(a[0]).lower() for a in attrs}
        for it in at.split(' ;; '):
            p = [s.strip() for s in it.split(' | ')]
            if len(p) == 4 and all(p):
                q = CN.canon(CANON, CBASE, p[0], p[1], p[2])
                if q: p[0], p[1] = q
                if KP.clean(p[0]).lower() not in have: attrs.append(p); have.add(KP.clean(p[0]).lower()); st['attr from old text'] += 1
    toks = TOK.get(sid, SER[sid]['tokens']); a = art(c)
    if len(SER[sid]['cards']) > 1: rk = ukit = '-'                 # a kit the writer read from one card is not the kit of the whole series
    kit = {l: k['kit'][l] for l in '23'} if k['kit']['src'] else {'2': [s.strip() for s in rk.split(' ; ')] if rk not in ('-', '') else [], '3': [s.strip() for s in ukit.split(' ; ')] if ukit not in ('-', '') else []}
    desc = {}
    for l, p1, p2, sz, pu in (('2', r1, r2, rs, rp), ('3', u1, u2, us, up)):
        s = fill(sz, attrs, toks, l); t = '<p>%s</p>\n<p>%s</p>' % (html.escape(p1.replace('{CODE}', a), quote=False), html.escape((p2 + (' ' + s if s else '')).strip(), quote=False))
        desc[l] = KP.add_blocks(t, l, '' if pu in ('-', '') else pu.strip(), kit[l]) + extra_blocks(k.get('extra', {}), l)
    st['kit ' + (k['kit']['src'] or ('writer' if kit['2'] else 'none'))] += 1; st['purpose'] += rp not in ('-', '')
    ph = PH.get(c, {}); out[c] = dict(desc=desc, attrs=attrs, main=ph.get('main', ''), gallery=ph.get('gallery'))
json.dump(out, open(B + '/content.json', 'w'), ensure_ascii=False, indent=0)
print(len(out), 'cards in content.json', dict(st)); print(len(bad), 'left out'); [print(*b) for b in bad[:30]]
