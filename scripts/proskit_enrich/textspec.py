#!/usr/bin/env python3
"""textspec.py <work dir> <cards json>: specs of the old RU / UK descriptions -> textspec.json
pid -> {attrs: [[key or "", ru, uk, RU name, UK name]], rest: [[kind, ru, uk]], bad: [...]}. Lines are paired by position, only when both languages have
the same structure. canon.tsv names the attribute, groups.tsv the headings of unnamed lines, devices.tsv the parts of a device, subst_*.tsv correct the
values. A named line without a key keeps key "" (later: own attribute or additional characteristics). No DB access."""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from blocks import blocks
H = os.path.dirname(os.path.abspath(__file__))
def tsv(f): return [l.rstrip('\n').split('\t') for l in open(os.path.join(H, f), encoding='utf-8') if l.strip() and not l.startswith('#')]
low = lambda s: re.sub(r'\s+', ' ', s.lower().replace('\u0451', '\u0435')).strip(' .:;-')
C, N, PRE = {}, {}, set()
for c in tsv('canon.tsv'):
    C[c[0]] = dict(id=c[1], ru=c[2], uk=c[3], unit=c[4])
    for n in (c[5] if len(c) > 5 else '').split(';'):
        n = n.strip()
        if n.startswith('@'): n = n[1:]; PRE.add(n)
        if n: N.setdefault(n, c[0])
G = {c[0]: (c[1], int(c[2])) for c in tsv('groups.tsv')}; DEV = {c[0]: c[1:] for c in tsv('devices.tsv')}; HEADS = {c[0] for c in tsv('heads.tsv')}
SUB = {l: [(re.compile(c[0]), c[1] if len(c) > 1 else '') for c in tsv('subst_%s.tsv' % l)] for l in ('ru', 'uk')}
def fix(s, l):
    for a, b in SUB[l]: s = a.sub(b, s)
    s = re.sub(r'\s+', ' ', s); s = re.sub(r'(?<=\d) ?[\u0445\u00d7*] ?(?=\d|\u00d8)', ' x ', s); s = re.sub(r'\u2300|\u03a6|\u03c6|\u0424(?= ?\d)|\u00f8(?= ?\d)', '\u00d8', s); s = re.sub(r'\u00d8 (?=\d)', '\u00d8', s)
    return re.sub(r'\u00b1 (?=\d)', '\u00b1', s).strip(' ;.,|')
nums = lambda s: sorted(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d)', '.', s)))
SPLIT = re.compile(r'^([^:|]{2,75}?)\s*(?::|\||\s-\s|\s-(?=\d)|-\s)\s*(\S.*)$')
w = lambda *a: re.compile(a[0], re.I)
SPEC_H = w('\u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442|\u043f\u0430\u0440\u0430\u043c\u0435\u0442\u0440')
KIT_H = w('^(\u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442|\u0441\u043e\u0441\u0442\u0430\u0432|\u0432 \u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442|\u0441\u043e\u0434\u0435\u0440\u0436\u0438\u043c)')
HANDLE = w('^(\u0440\u0443\u043a\u043e\u044f\u0442\u043a[\u0430\u0438]|\u0440\u0443\u0447\u043a\u0430)\\s*:?$'); BLADE = w('^(\u0440\u0430\u0431\u043e\u0447\u0430\u044f \u0447\u0430\u0441\u0442\u044c|\u043a\u043b\u0438\u043d\u043e\u043a|\u0441\u0442\u0435\u0440\u0436\u0435\u043d\u044c)\\s*:?$')
TOOL = re.compile(r"^(Pro'?s ?[Kk]it\s+)?(?=[A-Z0-9/.\-]*\d)[A-Z0-9]{2,}[A-Z0-9/.\-]*\s+[\u0410-\u042f\u0430-\u044f(\d]")
BARE = sorted(N, key=len, reverse=True)
def bare(a, b):
    """"Name value" without a colon"""
    l = a.lower().replace('\u0451', '\u0435')
    for n in BARE:
        if l.startswith(n) and len(l) > len(n) and l[len(n)] in ' ,(:':
            v = a[len(n):].strip(' ,:'); k = len(n.split()); u = b.split(); i = next((i for i, x in enumerate(u) if i and (x[:1].isdigit() or x == v.split()[0])), k)
            if re.match(r'[\d(\u00b1<>~A-Z\u00d8]', v) or n.startswith('\u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b') or n == '\u0446\u0432\u0435\u0442': return n, v, ' '.join(u[:i]), ' '.join(u[i:])
def one(x):
    r, u = ([b for b in blocks(x['desc'].get(l)) if b[0] != 'img'] for l in ('2', '3')); bad = []
    if len(r) != len(u): return dict(attrs=[], rest=[[k, t, ''] for k, t in r], uk=[t for k, t in u], bad=['structure %d/%d' % (len(r), len(u))])
    at, rest, sec, ctx, dev, grp = [], [], 'top', '', None, None
    tools = sum(k in ('li', 'row') and bool(TOOL.match(a)) for k, a in r) >= 5
    def add(k, v, z, n, m):
        v, z = fix(v, 'ru'), fix(z, 'uk')
        if not v or not z: return
        if nums(v) != nums(z): bad.append('%s: %s <> %s' % (n, v, z))
        if dev: v, z = dev[0] + ': ' + v, dev[1] + ': ' + z
        at.append([k, v, z, n.strip(), m.strip()])
    for (k, a), (k2, b) in zip(r, u):
        la = low(a); item = k in ('li', 'row')
        if la in DEV and sec != 'kit': dev = DEV[la]; grp = None; rest.append(['ctx', a, b]); continue
        if HANDLE.match(a): ctx = 'handle'; rest.append(['ctx', a, b]); continue
        if BLADE.match(a): ctx = 'blade'; rest.append(['ctx', a, b]); continue
        if item and sec != 'kit' and la in G and (a.rstrip().endswith(':') or sec == 'spec'): grp = [G[la][0], G[la][1], a.strip(' :'), b.strip(' :')]; rest.append(['ctx', a, b]); continue
        if k == 'h' or (k == 'p' and (la in HEADS or len(a) < 90 and a.endswith(':'))):
            sec = 'spec' if SPEC_H.search(a) else 'kit' if KIT_H.match(a) else 'other'; ctx = ''; dev = grp = None; rest.append(['h:' + sec, a, b]); continue
        m, n = SPLIT.match(a), SPLIT.match(b); key = N.get(low(m[1])) if m else None
        if item and tools and TOOL.match(a): rest.append(['kit', a, b]); continue
        if item and sec != 'kit' and key and not n and not re.search('[\u0410-\u044f]{3,}', m[2]): n = re.match('(.*)', C[key]['uk'] + ': ' + m[2]); n = SPLIT.match(n[1])
        if item and sec != 'kit' and key and n and len(m[2]) < 400:
            nm = low(m[1]); v, z = m[2], n[2]
            if nm in PRE: v, z = m[1].strip() + ': ' + v, n[1].strip() + ': ' + z
            if ctx == 'handle': key = {'mat': 'mat_handle', 'mat_blade': 'mat_handle', 'oal': 'len_handle'}.get(key, key)
            if ctx == 'blade': key = {'mat': 'mat_blade', 'oal': 'len_shaft'}.get(key, key)
            if nm not in PRE: grp = None
            add(key, v, z, m[1], n[1]); continue
        if item and sec in ('spec', 'other') and grp and grp[0] != '=' and grp[1] > 0 and len(a) < 160: grp[1] -= 1; add(grp[0], a, b, grp[2], grp[3]); continue
        q = bare(a, b) if item and sec == 'spec' and not m else None
        if q: add(N[q[0]], q[1], q[3], q[0], q[2]); continue
        if item and m and n and sec == 'spec': add('', m[2], n[2], m[1], n[1]); continue
        if sec == 'kit' and k in ('li', 'row', 'p'): rest.append(['kit', a, b])
        else: rest.append([k if k != 'li' else 'li:' + sec, a, b])
    return dict(attrs=at, rest=rest, bad=bad)
if __name__ == '__main__':
    W, F = sys.argv[1], sys.argv[2]; A = json.load(open(F)); O = {p: one(x) for p, x in A.items()}; json.dump(O, open(W + '/textspec.json', 'w'), ensure_ascii=False)
    c = collections.Counter(); un = collections.Counter(); B = open(W + '/textspec_bad.txt', 'w')
    for p, o in O.items():
        c['attrs'] += len(o['attrs']); c['cards with attrs'] += bool(o['attrs']); c['bad'] += len(o['bad']); [B.write(p + '\t' + b + '\n') for b in o['bad']]
        for a in o['attrs']:
            if not a[0]: un[low(a[3])] += 1; c['no key'] += 1
        for k, a, b in o['rest']: c[k] += 1
    print(dict(c)); open(W + '/textspec_names.txt', 'w').write('\n'.join('%d\t%s' % (v, k) for k, v in un.most_common()))
    open(W + '/textspec_li.txt', 'w').write('\n'.join('%s\t%s' % (p, a) for p, o in O.items() for k, a, b in o['rest'] if k in ('li:spec', 'row')))
