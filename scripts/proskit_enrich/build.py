#!/usr/bin/env python3
"""build.py <work dir>: textspec.json (old texts) + makerspec.json (maker) -> attrs.json: pid -> [[key or "", RU name, UK name, ru, uk, source]]
Order: what the old text says stays; the maker fills what is missing. Conflicts go to conflicts.tsv, untranslated values to need_tr.tsv.
Data files next to the script: canon, maker_map, props, val_tr (EN value -> RU, UK), keep (pid, key: the old text wins), manual (pid, name or key, ru, uk).
On a conflict the maker wins (his own site), keep.tsv lists the exceptions. Rows of the DB come first and stay."""
import collections, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from textspec import tsv, C, N, fix, low, nums
W = sys.argv[1]; T = json.load(open(W + '/textspec.json')); M = json.load(open(W + '/makerspec.json')); A = json.load(open(W + '/cards_ls_0.json'))
opt = lambda f: tsv(f) if os.path.exists(os.path.join(H, f)) else []
MAP = [(re.compile(c[0]), c[1]) for c in tsv('maker_map.tsv')]; PROPS = {c[0]: c[1:4] for c in tsv('props.tsv')}; KEEPT = {(c[0], c[1]) for c in opt('keep.tsv')}
TR = {c[0]: c[1:3] for c in opt('val_tr.tsv')}; MAN = collections.defaultdict(list)
for c in opt('manual.tsv'): MAN[c[0]].append(c[1:])
F = lambda s: [float(x) for x in nums(s)]
UNIT = {'\u043c\u043c': '(?:\u043c\u043c|mm)', '\u0433': '(?:\u0433|\u0433\u0440|\u0433\u0440\u0430\u043c\u043c|\u0433\u0440\u0430\u043c|g)', '\u0412\u0442': '\\(?(?:\u0412\u0442|W)\\)?', '\u0448\u0442': '\u0448\u0442', '\u043a\u0433': '(?:\u043a\u0433|kgs?|kgx)', '\u043d\u043c': '(?:\u043d\u043c|nm)', 'HRC': '(?:HRC?S?)'}
def unit(k, v):
    """the unit that the attribute name already holds leaves the value; kg -> g and cm -> mm for a plain number"""
    u = C[k]['unit'] if k in C else '-'
    if u == '-': return v
    m = re.fullmatch('(?:\u043f\u0440\u0438\u0431\u043b\\. )?([\\d.,]+)\\s*(\u043a\u0433|kgs?)\\.?', v)
    if u == '\u0433' and m: return ('%g' % (float(m[1].replace(',', '.')) * 1000)) if '.' in m[1] or ',' in m[1] or len(m[1]) < 4 else v
    m = re.fullmatch('([\\d.,]+)\\s*\u0441\u043c', v)
    if u == '\u043c\u043c' and m: return '%g' % (float(m[1].replace(',', '.')) * 10)
    if u == 'HRC': v = re.sub('\\s*\\b(HRCS?|HRS)\\b\\s*', ' ', v).strip(); v = re.sub(r'(?<=\d)\s*[\u00b0\u02da]', '', v) if not re.search('[\u0410-\u044f]', v) else v; return re.sub(r'\s*(\u00b1|~)\s*', r'\1', v.replace('+/-', '\u00b1')) .replace('48+3', '48\u00b13').replace('43+3', '43\u00b13').replace('55+3', '55\u00b13')
    w = re.sub(r'(?<=\d)\s*' + UNIT[u] + r'\b\.?(?=\s*(?:x|\u00b1|$))', '', v, flags=re.I) if not re.search('[\u0410-\u042f\u0430-\u044f"]{4,}', v) else v
    return w.strip() if not re.search(r'[A-Za-z\u0410-\u044f]{2,}', w.replace('\u043c\u043c', '')) or w == v else v
WORDS = [('mm\u00b2|mm2', '\u043c\u043c\u00b2', '\u043c\u043c\u00b2'), ('mm', '\u043c\u043c', '\u043c\u043c'), ('kgs?', '\u043a\u0433', '\u043a\u0433'), ('gm?', '\u0433', '\u0433'), ('V', '\u0412', '\u0412'), ('W', '\u0412\u0442', '\u0412\u0442'), ('Hz', '\u0413\u0446', '\u0413\u0446'), ('ml', '\u043c\u043b', '\u043c\u043b'), ('cm', '\u0441\u043c', '\u0441\u043c')]
KEEP = re.compile(r'^(?:[\d.,\s/~\u00b1+x\u00d8\u00b0:;()"\'#\u2126\u03a9%<>=\u2264\u2265-]|\b(?:AWG|DIN|JIS|HEX|SQ|HRC|HV|HR30N|AC|DC|AISI|SAE|SUS|PP|TPR|TPE|ABS|PVC|PC|POM|PS|PE|S\d\dC|SK\d|SS\d+|SCM ?\d+|SPCC|FCD\d+|65Mn|65mn|50CrV|55Cr-Ni|Cr-Mo|Cr-V|S2|J2|RJ|UTP|STP|LED|LEDs|\d+[A-Z]?|[A-Z]{1,3}\d*[A-Z]?|[A-Z0-9]+-[A-Z0-9-]+)\b)*$')
def value(k, v):
    """EN value -> RU, UK or None"""
    v = re.sub(r'\s*/\s*$', '', v.strip()); q = re.sub(r'\s+', ' ', v)
    if q in TR: return TR[q]
    if q.lower() in LOWTR: return LOWTR[q.lower()]
    r = u = q
    for a, b, c in WORDS: r = re.sub(r'(?<![A-Za-z])(?:' + a + r')(?![A-Za-z])', b if not a.startswith('V') and a != 'W' or re.search(r'\d\s*' + a, r) else a, r) if re.search(r'\d\s*(?:' + a + r')(?![A-Za-z])', r) else r
    u = r; s = re.sub('[\u0410-\u044f\u00b2]+', '', r)
    if KEEP.match(s): r = re.sub(r'(?<=\d)(?=[\u0410-\u044f])', ' ', r); return [fix(r, 'ru'), fix(r, 'uk')]
    return None
STEEL = re.compile(r'(?:AISI|SAE|SCM|SKD?|SS|S\d\dC|55Cr-Ni|65Mn|50CrV|SUS|SNCM|3Cr13|CrV|A2)[ -]?[A-Z0-9-]*$')
def steel(k, t):
    if k in ('mat', 'mat_blade', 'mat_knife', 'mat_body', 'mat_tip', 'mat_handle') and STEEL.fullmatch(t[0]): t = [re.sub(r'(?<=SCM) (?=4)', '', t[0])] * 2; return ['\u0441\u0442\u0430\u043b\u044c ' + t[0]] * 2
    return t
BYID = {}; [BYID.setdefault(c['id'], k) for k, c in C.items() if c['id'] != '-']
LOWTR = {k.lower(): v for k, v in TR.items()}
dbc = []; O, need, conf, st = {}, collections.defaultdict(list), [], collections.Counter()
for p, x in A.items():
    o = []; idx = {}
    def put(k, rn, un, r, u, src):
        if k: rn, un = C[k]['ru'], C[k]['uk']
        r, u = unit(k, r), unit(k, u); i = idx.get(k or low(rn))
        if i is None: idx[k or low(rn)] = len(o); o.append([k, rn, un, r, u, src]); return
        y = o[i]
        if low(r) in low(y[3]) or (F(r) and set(F(r)) <= set(F(y[3])) and src != 'text'): return
        if src == 'text': y[3] += '; ' + r; y[4] += '; ' + u
        else: return y
    db = {}
    for i, l, n, t in x['attrs']: db.setdefault(i, {})[l] = (n, html.unescape(html.unescape(t)).strip())
    for i, d in db.items():
        if '2' in d and '3' in d:
            k = BYID.get(i) or N.get(low(d['2'][0]), ''); q = k if k and k not in idx else ''; idx[q or low(d['2'][0])] = len(o); o.append([q, d['2'][0], d['3'][0], d['2'][1], d['3'][1], 'db:' + i])
    prop = {'props': [], 'magn': []}
    for k, r, u, rn, un in T[p]['attrs']:
        i = idx.get(k or low(rn))
        if i is not None and o[i][5].startswith('db') and set(F(r)) != set(F(o[i][3])): dbc.append((p, o[i][1], o[i][3], r))
        if i is not None and o[i][5].startswith('db'): continue
        put(k, rn, un, *(steel(k, [r, u]) if r == u else [r, u]), 'text')
    for k, a, b in T[p]['rest']:
        if k.startswith('li') or k == 'row':
            if low(a) in PROPS and PROPS[low(a)][1:] not in prop[PROPS[low(a)][0]]: prop[PROPS[low(a)][0]].append(PROPS[low(a)][1:])
    for g, z in prop.items():
        if z: put(g, '', '', ', '.join(q[0] for q in z), ', '.join(q[1] for q in z), 'text')
    kit = [(fix(a, 'ru'), fix(b, 'uk'), a) for k, a, b in T[p]['rest'] if k == 'kit']
    if kit and all(b for a, b, c in kit):
        def join(i): return re.sub(r'([:;]);', r'\1', ''.join(z[i] + (' ' if z[2].rstrip().endswith(':') else '; ') for z in kit)).strip(' ;:')
        if len(kit) > 1: put('kit', '', '', join(0), join(1), 'text')
    m = M.get(p)
    if m:
        rows = []; sd = re.search(r'screwdriver|s/d|driver', m['title'], re.I); keys = []
        for q, v in m['rows']:
            k = next((k for a, k in MAP if a.fullmatch(q.lower().strip())), None)
            if k == '-' or re.search(r'opens in a new tab', q + v): continue
            if q.lower() in ('a', 'b', 'c', 'd', 'e') and not sd: k = None
            if q.lower() == 'b' and v in ('+', '-'): continue
            rows.append([k, q, v]); keys.append(k)
        if 'hrc_edge' not in keys:
            for r in rows: r[0] = 'hrc' if r[0] == 'hrc_body' else r[0]
        elif 'hrc' in idx and 'hrc_body' in keys:  # the maker gives both hardnesses, one common line of the old text is one of them
            i = idx['hrc']; b = [set(F(r[2])) for r in rows if r[0] in ('hrc_edge', 'hrc_body')]
            if any(set(F(o[i][3])) <= z for z in b): o[i][0] = 'DROP'; idx.pop('hrc')
        for k, q, v in rows:
            t = value(k, v)
            if t is None: need[(k or '?', q, v)].append(p); continue
            if not t[0]: continue
            if not k: need[('?', q, v)].append(p); continue
            if k == 'magn' and k in idx: o[idx[k]][3:6] = t[0], t[1], 'maker'; continue
            t = steel(k, t); old = o[idx[k]][3] if k in idx else ''; y = put(k, '', '', t[0], t[1], 'maker')
            if y is None: continue
            words = k in ('use', 'compat', 'cable', 'kit', 'pack', 'heater', 'light', 'supply', 'mat_handle', 'mat_lens', 'color', 'props', 'plug') or (k.startswith('mat') and not F(t[0]))
            win = not ((p, k) in KEEPT or words or y[5] == 'maker' or low(t[0]) in low(old))
            conf.append((p, k, old, unit(k, t[0]), 'maker' if win else 'text', m['slug'], q))
            if win: y[3:6] = unit(k, t[0]), unit(k, t[1]), 'maker' if not y[5].startswith('db') else y[5] + ' maker'
    for n, r, u in MAN.get(p, []):
        k = n if n in C else ''; rn, un = (C[k]['ru'], C[k]['uk']) if k else n.split('|'); i = idx.get(k or low(rn))
        if r == '-':
            if i is not None: o[i][0] = 'DROP'
        elif i is None: o.append([k, rn, un, r, u, 'manual'])
        else: o[i][3:6] = r, u, 'manual'
    O[p] = [y for y in o if y[0] != 'DROP']; st['cards'] += bool(O[p]); st['attrs'] += len(O[p])
json.dump(O, open(W + '/attrs.json', 'w'), ensure_ascii=False)
open(W + '/need_tr.tsv', 'w').write('\n'.join('\t'.join((k[0], k[1], k[2], str(len(v)), ','.join(v[:4]))) for k, v in sorted(need.items(), key=lambda z: (z[0][0], z[0][1]))))
open(W + '/db_conflicts.tsv', 'w').write('\n'.join('\t'.join(c) for c in dbc)); open(W + '/conflicts.tsv', 'w').write('\n'.join('\t'.join(c) for c in conf)); print(dict(st), 'need', len(need), 'conflicts', len(conf))
