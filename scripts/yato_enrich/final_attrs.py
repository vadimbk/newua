#!/usr/bin/env python3
"""final_attrs.py <attr_dict.tsv> <work dir> ..: maker_attrs.json + rest rows + the attributes of the card -> attrs_final.json: pid -> [[RU name, UK name, ru, uk]] and attr_plan.json: pid -> {attrs, del}.
Same name: the maker wins, except richer clothes sizes. An old attribute goes only when it repeats a maker row (syn.tsv). A new name needs 3+ cards of all TOYA brands
(owner's rule for YATO), rarer ones become rows of their own (5th field 'ext') in the group "Дополнительные характеристики" (Vadym 2026-12-22,
was one attribute holding "Имя: значение; ..."; an old such list of the card is split the same way, ext_rows.py). Prints what is lost (must be nothing) and one-language values."""
import collections, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import ext_rows; EXT = ext_rows.EXT
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip() and l[0] != '#']
SHOP = {}
for a in rd(sys.argv[1]):
    if a[1] == '8': SHOP[a[4], a[5]] = int(a[2])
SY = collections.defaultdict(dict)
for a, b, h in rd(H + '/syn.tsv'): SY[a][b] = h
CF = dict(l.split('\t') for l in open(H + '/code_fix.tsv').read().split('\n') if l); FIXED = lambda p: CF.get(str(p.get('product_id')))  # spare parts and cards with a foreign code in upc
def code(p):
    if FIXED(p): return FIXED(p)
    n = re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip(); m = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z-]*)', p['upc']) or re.search(r'Y[TG]-(\d[\dA-Z-]*)', p['name'].get('2', '')); return n if re.fullmatch(r'\d{4,6}', n) else re.sub(r'\s', '', m.group(0)) if m else n
dec = lambda s: html.unescape(html.unescape(s or '')).strip()
nv = lambda s: re.sub(r'[\s."\']', '', dec(s).lower().replace(',', '.').replace('\u0445', 'x').replace('\u00d7', 'x'))
num = lambda s: tuple(re.findall(r'\d+(?:\.\d+)?', dec(s).replace(',', '.')))
RUL = re.compile('[\u0456\u0457\u0454\u0491\u0406\u0407\u0404]'); UKL = re.compile('[\u044b\u044d\u044a\u0451\u042b\u042d\u042a]')
CL = {'3xl': 'xxxl', '2xl': 'xxl', '4xl': 'xxxxl'}
clean = lambda s: re.sub(r'\s+', ' ', re.sub(r'\s*,(\s*,)+', ',', s.replace('<', 'менее ').replace('>', 'более ') if re.search('[<>]', s) else s)).strip(' ,;')
def uk_sign(s): return re.sub(r'\s+', ' ', s.replace('<', 'менше ').replace('>', 'понад ')).strip(' ,;')
LU = {'V': '\u0412', 'mm': '\u043c\u043c', 'A': '\u0410', 'W': '\u0412\u0442', 'MPa': '\u041c\u041f\u0430', 'Hz': '\u0413\u0446', 'HZ': '\u0413\u0446'}
unit = lambda s: re.sub(r'(?<=[\d)])(\s*)(V|mm|A|W|MPa|H[zZ])(?=[\s,;.)/]|$)', lambda m: (m.group(1) or ' ') + LU[m.group(2)], s)  # Latin units of the maker
def near(a, b):
    """85 and 86 mm: the same size, rounded"""
    a, b = num(a), num(b); return len(a) == len(b) == 1 and float(b[0]) > 0 and abs(float(a[0]) / float(b[0]) - 1) <= .04
PF = {(a[0], a[1]): a[2:] for a in rd(H + '/pid_fix.tsv')}  # wrong values of the maker, by card
PD = {a[0]: set(a[1:]) for a in rd(H + '/pid_del.tsv')}  # attributes that came with the text of another product
OF = collections.defaultdict(list)
for a in rd(sys.argv[2] + '/old_facts.tsv'): OF[a[0]].append(a[1:])
J = {}; use = collections.Counter(); st = collections.Counter(); bad = []
for W in sys.argv[2:]:
    A = json.load(open(W + '/before_ls_dump.json')); M = json.load(open(W + '/maker_attrs.json')); R = collections.defaultdict(list); J[W] = {}
    if os.path.exists(W + '/rest.tsv'):
        for a in rd(W + '/rest.tsv'):
            if len(a) == 5 and a[1] != 'CONFLICT' and all(a[1:]): R[a[0]].append(a[1:])
    for i, p in A.items():
        mk = {}
        for r in list(M.get(code(p), [])) + R.get(i, []):
            r = [r[0], r[1], clean(r[2]), uk_sign(r[3])]
            if (i, r[0]) in PF: r[2:] = PF[i, r[0]]
            if r[2] and r[3] and (r[0], r[1]) not in mk: mk[r[0], r[1]] = [r[2], r[3]]
        for r in OF.get(i, []):  # facts of the old description, only what neither the maker nor the card has
            if r[0] not in {k[0] for k in mk} and r[0] not in {dec(a[2]) for a in p['attrs']}: mk[r[0], r[1]] = [clean(r[2]), uk_sign(r[3])]; st['from the old text'] += 1
        ru = {}; uk = {}
        for a in p['attrs']: (ru if a[1] == '2' else uk)[a[0]] = (dec(a[2]), dec(a[3]))
        out = dict(mk); de = []; names = {k[0]: k for k in mk}
        for aid in sorted(set(ru) | set(uk), key=int):
            r, u = ru.get(aid), uk.get(aid)
            if not r or not u: st['old row in one language'] += 1; continue
            k = (r[0], u[0]); t = names.get(k[0])
            if t:  # same RU name
                v = mk[t]; sz = lambda s: CL.get(s, s)
                if k[0] == 'Размер' and sz(nv(v[0])) == sz(re.sub(r'\(.*?\)|/.*', '', nv(r[1]))): out[t] = [r[1], u[1]] if len(r[1]) > len(v[0]) else v; st['size kept'] += 1
                elif nv(r[1]) != nv(v[0]): st['maker value instead of ours'] += 1
                else: st['the same'] += 1
                if t != k: de.append(k); st['other UK name'] += 1
                continue
            hit = [b for b, h in SY.get(k[0], {}).items() if b in names and (h == 's' or nv(mk[names[b]][0]) == nv(r[1]) or num(r[1]) and num(r[1]) == num(mk[names[b]][0]) or near(r[1], mk[names[b]][0]))]
            if hit: de.append(k); st['repeats a maker row'] += 1
            else: out[k] = [r[1], u[1]]; st['old kept'] += 1
        for k in [k for k in out if k[0] in PD.get(i, ())]: del out[k]; de.append(k); st['foreign row'] += 1
        J[W][i] = dict(attrs=out, del_=de, n0=len(set(ru) & set(uk)))
        for k in mk: use[k] += 1
rare = {k for k, c in use.items() if c < 3 and SHOP.get(k, 0) < 3}; new = {k for k, c in use.items() if k not in SHOP and k not in rare}; less = 0
for W, X in J.items():
    F = {}; PL = {}
    for i, c in X.items():
        a = c['attrs']; ex = [(k, a.pop(k)) for k in [k for k in a if k in rare]]; st['rare rows'] += len(ex); o = a.pop(EXT, None)
        if o:  # the old list of the card: its parameters become rows too, unless the card has the name already
            xr = ext_rows.split(*o)
            if xr is None: a[EXT] = o; st['old list not split'] += 1
            else:
                have = {k[0].lower() for k in a} | {k[0].lower() for k, v in ex}; ex += [((r[0], r[1]), r[2:4]) for r in xr if r[0].lower() not in have]; c['del_'].append(EXT); st['old list split'] += 1
        for k, v in list(a.items()) + ex:
            if RUL.search(k[0] + v[0]) or UKL.search(k[1] + v[1]): bad.append((i, k[0], v[0][:60], v[1][:60]))
        uk = lambda v: unit(v).replace("\u0440\u0456\u0436\u0443\u0447", "\u0440\u0456\u0437\u0430\u043b\u044c\u043d")
        F[i] = [[k[0], k[1], unit(v[0]), uk(v[1])] for k, v in a.items()] + [[ext_rows.short(k[0]), ext_rows.short(k[1]), unit(v[0]), uk(v[1]), 'ext'] for k, v in ex]; PL[i] = dict(attrs=F[i], **{'del': c['del_']}); less += len(F[i]) < c['n0'] - len(c['del_'])
    json.dump(F, open(W + '/attrs_final.json', 'w'), ensure_ascii=False); json.dump(PL, open(W + '/attr_plan.json', 'w'), ensure_ascii=False)
    n = [len(v) for v in F.values()]; o = [c['n0'] for c in X.values()]; print(W, len(F), 'cards; attributes', sum(o), '->', sum(n), '; without', sum(x == 0 for x in o), '->', sum(x == 0 for x in n), '; below 3', sum(x < 3 for x in n))
print(dict(st), 'new names', len(new), 'rare', len(rare), 'cards that lose', less, 'language', len(bad)); [print('  ', *b, sep=' | ') for b in bad[:25]]
