#!/usr/bin/env python3
"""norm.py <dir> <all_attrs.tsv>: facts.json -> norm.json: per card the complete list of the maker's parameters, one entry per attribute of
the shop: {ids | pair | name (EN, not mapped), yes, parts [[label, value, accuracy]]}, all in English. Prints the strings without a translation."""
import json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from units import left
UNIT = re.compile(r'\s*\((?:m?V|m?A|\u03a9|F|H|Hz|\u00b0C|\u00b0C/\u00b0F|\u00b0F|%|s|h|min|g|mm|nm|dBm|nS|ns|W|VA|VAR|\u00b0|M|HZ|Fc|FC|Lux|LUX|mg/m\u00b3|V AC/DC)\)\s*$')
MAP = [l.rstrip('\n').split('\t') for l in open(f'{HERE}/attr_map.tsv') if l.strip() and l[0] != '#']; MAP = [(re.compile(a), b, c) for a, b, c in MAP]
PM = [l.rstrip('\n').split('\t') for l in open(f'{HERE}/param_map.tsv') if l.strip() and l[0] != '#']; PM = [(re.compile(a), b, c) for a, b, c in PM]
EXPLODE = {'lens', 'system', 'hose', 'battery', 'working conditions', 'application environment'}
VOLT = re.compile(r'^(\d+)\s*V$')
def target(n):
    q = UNIT.sub('', n).strip().lower()
    for rx, ids, mode in MAP:
        if rx.search(n.lower()) or rx.search(q):
            if mode == 'psu': break
            return ['new', *ids[4:].split('|')] if ids.startswith('NEW:') else ['ids', ids, mode]
    for rx, r, u in PM:
        if rx.search(q): return ['skip'] if r == '-' else ['ids', r[1:], 'value'] if r[0] == '#' else ['new', r, u]
    return ['en', q]
def part(v):
    """'range, accuracy +-x' and 'label: value' / 'label / value' -> [label, value, accuracy]"""
    lab = ''; m = re.match(r'^([^:/]{2,60}): (?=\S)', v)
    if m and re.search('[A-Za-z]{3}', m.group(1)) and not re.search(r'\d\s*(?:[mkM]?(?:V|A)|lux|knots|mph|fpm)\b', m.group(1), re.I): lab, v = m.group(1).strip(), v[m.end():].strip()
    else:
        m = re.match(r'^(\d+V|[A-Z][A-Za-z.() ]{2,45}|[JKTERSBN]|Type [A-Z]|Wre\d+|Pt\d+|Cu\d+) / ', v)
        if m: lab, v = m.group(1).strip(), v[m.end():].strip()
    acc = ''; m = re.search(r'(?:^|,\s*)accuracy\s+(?=\S)(.*)$', v)
    if m and re.match(r'^[<(\u2264\u00b1]', m.group(1)): acc, v = m.group(1).strip(), v[:m.start()].strip()
    return [lab, v, acc]
def norm(rows):
    o = collections.OrderedDict()
    def put(t, name, p, yes):
        k = json.dumps(t[:2] if t[0] != 'en' else t); e = o.setdefault(k, {'t': t, 'name': name, 'yes': False, 'parts': []})
        if yes: e['yes'] = True
        elif p not in e['parts']: e['parts'].append(p)
    for a, b in rows:
        b = re.sub(r'\s*/?\s*Obsolete\s*$', '', b, flags=re.I).strip()
        if not b: continue
        if re.search(r'\(\u00b0F\)', a) or '\u00b0F' in b and '\u00b0C' not in b: continue
        if re.search(r'^stand\w* accessor|^accessor|^optional', a, re.I): put(['ids', '3824,2056,3627', 'kit'], a, ['', b, ''], False); continue
        n = a.strip()
        if VOLT.match(n): put(['new', '\u0421\u043e\u043f\u0440\u043e\u0442\u0438\u0432\u043b\u0435\u043d\u0438\u0435 \u0438\u0437\u043e\u043b\u044f\u0446\u0438\u0438', '\u041e\u043f\u0456\u0440 \u0456\u0437\u043e\u043b\u044f\u0446\u0456\u0457'], n, [n, *part(b)[1:]] if not part(b)[0] else [n, b, ''], False); continue
        if b == '+':
            q = [x.strip() for x in n.split('/')]; ok = len(q) > 1 and '(' not in n and all(len(re.findall('[A-Za-z]', x)) > 3 and not re.search(r'^(low|high|auto|relative|absolute|area|audible|visual|unit|count)\b.{0,6}$|\\b(AC|DC|ACV|high|low|auto|manual|relative|audible|rotating speed)$|^(DC|DCV|K) |^\d', x, re.I) for x in q)
            for x in q if ok and target(n)[0] == 'en' else [n]:
                t = target(x); w = re.search(r'IP\d\d|RS-?232|USB|Bluetooth', x); d = re.search(r'\b(\d) ?m drop', x)
                if t[-1] in ('value', '\u0406\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0438') and w or t[0] == 'new' and w: put(t, x, ['', w.group(0), ''], False); continue
                if d: put(t, x, ['', d.group(1) + 'm', ''], False); continue
                put(t, x, None, True)
            continue
        p = part(b); m = re.match(r'^(\u221a|\u2714|\u2713)\s*[:,(]?\s*(.*?)\)?$', b)
        if m: put(target(n), n, ['', m.group(2), ''], not m.group(2)); continue
        if n.lower() in EXPLODE and p[0]: n, p = 'Operating humidity' if p[0].lower() == 'humidity' else p[0], ['', p[1], p[2]]
        if re.match('insulation res', n, re.I) and re.match('(load current|short.circuit current|test voltages)$', p[0], re.I): n, p = p[0], ['', p[1], p[2]]
        t = target(n)
        if n == 'CURRENT': t = ['new', 'Максимальный ток', 'Максимальний струм']
        elif n == 'VOLTAGE': t = ['new', 'Максимальное напряжение', 'Максимальна напруга']
        elif n == 'SIZE' and re.search(r'\dU$', b): t = ['new', 'Формат корпуса', 'Формат корпусу']
        if t[0] == 'skip': continue
        put(t, n, p, False)
    return list(o.values())
if __name__ == '__main__':
    D = sys.argv[1]; F = json.load(open(f'{D}/facts.json')); from strict import load; TM, _ = load(D); R = {p: norm(f['rows']) for p, f in F.items()}
    json.dump(R, open(f'{D}/norm.json', 'w'), ensure_ascii=False); N = collections.Counter(); V = collections.Counter(); T = collections.Counter()
    for p, l in R.items():
        for e in l:
            T[e['t'][0]] += 1
            if e['t'][0] == 'en' and ('p', e['t'][1]) not in TM and ('p', e['name']) not in TM: N[e['name']] += 1
            for lab, v, a in e['parts']:
                if lab and left(lab) and ('p', lab) not in TM: N[lab] += 1
                for x in (v, a):
                    if x and left(x) and ('v', x) not in TM and ('v', 'accuracy ' + x) not in TM: V[x] += 1
    print(dict(T), 'names', len(N), 'values', len(V), sum(map(len, V))); json.dump([N.most_common(), V.most_common()], open(f'{D}/need_tr.json', 'w'), ensure_ascii=False)
    U = collections.Counter((e['t'][1], bool(e['parts'])) for l in R.values() for e in l if e['t'][0] == 'en'); print(len(U)); print('; '.join(f'{k[0]}{"" if k[1] else " +"} {n}' for k, n in U.most_common(400) if k[1])[:7000])
