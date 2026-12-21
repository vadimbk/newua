#!/usr/bin/env python3
"""facts.py <dir>: models.json + match.tsv -> facts.json (per card: spec rows, features, intro sentences, photos, all in
English, only what belongs to the model of the card) and strings.tsv (unique texts to translate). No DB access."""
import json, re, sys, collections
D = sys.argv[1]
P = json.load(open(f'{D}/models.json'))
LIG = {'\ufe64': '<', '\ufe65': '>', '\ufb02': 'fl', '\ufb00': 'ff', '\ufb01': 'fi', '\u2103': '\u00b0C', '\u2109': '\u00b0F', '\uff5e': '~', '\uff0d': '-', '\uff1c': '<', '\uff1e': '>',
       '\uff0b': '+', '\uff05': '%', '\uff0c': ', ', '\uff1b': '; ', '\uff1a': ': ', '\uff08': '(', '\uff09': ')', '\u2126': '\u03a9', '\u00b5': '\u03bc',
       '\uff02': '"', '\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"', '\u00d7': 'x', '\u2573': 'x', '\u3001': ', ', '\xa0': ' ', '\u2605': '',
       '\u203b': '', '\u25cf': '', '\u2022': '', '\u2013': '-', '\u2014': '-', '\u2212': '-', '\u223c': '~', '\u200b': ''}
YES = re.compile(r'^(\u221a|\u2714|\u2713|yes|Y|have|built-in)$', re.I); NO = re.compile(r'^(-+|/|no|none|n/?a|x|)$', re.I)
SKIP = re.compile(r'carton|packing|packag|quantity per|^picture|^image|^price|^model$|^series|certificat|gross weight|product colou?r|barcode|moq|optional accessor', re.I)
def clean(s):
    for a, b in LIG.items(): s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip()
def mk(s): return re.sub(r'[\s\-_]+', '', s.upper())
TOK = re.compile(r'(?<![A-Za-z])((?:UTi?[A-Z]{0,2}|LM|LD|UPO|MSO|UDP|USG|UAP)[\- ]?\d[\w+\-]*(?:/(?:[A-Z]{0,3}\d+[\w+\-]*|[A-Z]\+?))*)')
def expand(t):
    out, base = [], ''
    for p in t.split('/'):
        if re.match(r'^(UT|LM|LD|UPO|MSO|UDP|USG|UAP)', p, re.I): base = p
        elif re.match(r'^\d', p) and base: p = re.sub(r'\d.*$', '', base) + p
        elif base: p = re.sub(r'(\d)[A-Z+]*$', r'\1', base) + p
        out.append(mk(p))
    return out
def named(s):
    o = []
    for t in TOK.findall(s): o += expand(t.rstrip('-'))
    return o
def for_model(v, me, models):
    """keep only the parts of a shared cell that belong to the model"""
    me = mk(me); v = re.sub(r'^' + TOK.pattern + r'\s*-\s+', lambda m: '' if me in named(m.group(1)) else m.group(0), v)
    seg = [x for x in re.split(r';\s*', v) if x]
    if len(seg) > 1 and any(re.match(r'^\s*' + TOK.pattern + r'[^:]*:', x) for x in seg):
        o = []
        for x in seg:
            h, _, t = x.partition(':'); n = named(h)
            if not n: o.append(x)
            elif me in n: o.append(t.strip())
        v = '; '.join(o)
    elif re.match(r'^' + TOK.pattern + r'[^:]{0,40}: ', v):
        h, _, t = v.partition(':'); n = named(h)
        if me in n and not named(t): v = t.strip()
        elif me not in n and not named(t): return ''
    def item(m):  # "temperature probe (UT39C+/E+)", "9.99mF (UT60EU/UT60BT)": the item of another model is dropped
        n = named(m.group(3))
        return m.group(0) if not n else (m.group(1) + m.group(2) if me in n else '')
    v = re.sub(r'(^|[/,;]\s*)([^/,;()]+?)\s*\(([^()]*)\)', item, v)
    return re.sub(r'^\s*[/,;]\s*', '', v).strip()
def value(rg, v, me, ms):
    rg, v = clean(rg), clean(v)
    if NO.match(v) or v.lower() == 'optional': return None
    rg = for_model(rg, me, ms) if named(rg) else rg
    if YES.match(v): return rg or '+'
    v = for_model(v, me, ms) if named(v) else v
    if not v: return None
    if rg and rg != v: return f'{rg}, accuracy {v}' if re.match(r'^[<(]*\s*[\u00b1(]', v) else f'{rg}: {v}'
    return ('accuracy ' + v) if v.startswith('\u00b1') else v
QTY = r'[<>\u2264\u2265]?\s*-?\d[\d.,]*\s*[A-Za-z\u03a9\u03bc%\u00b0/\u00b3]*'
def num1(s):
    m = re.search(r'\d+(?:\.\d+)?', s.replace(',', '')); return float(m.group(0)) if m else None
def step(v):
    """'6V ; 0.001V' (range ; resolution in one cell) -> '6V (step 0.001V)'"""
    m = re.fullmatch(r'(' + QTY + r'(?:\s*[~-]\s*' + QTY + r')?)\s*[;/]\s*(' + QTY + r')(.*)', v)
    if m and ';' in v and num1(m.group(2)) is not None and num1(m.group(2)) < (num1(m.group(1).split('~')[-1]) or 0): return f'{m.group(1).strip()} (step {m.group(2).strip()}){m.group(3)}'
    return v
def cells(r):
    """row of a table without a model column: name, then range / step / accuracy in any order"""
    c = [clean(x) for x in r[1:]]; c = [x for i, x in enumerate(c) if x and x not in c[:i]]
    acc = [x for x in c if re.match(r'^[<(\u2264]*\s*[\u00b1]', x)]; rest = [x for x in c if x not in acc]
    if len(rest) == 2 and re.fullmatch(QTY, rest[1]) and re.search(r'\d', rest[0]): v = f'{rest[0]} (step {rest[1]})'
    else: v = ': '.join(rest)
    return v + (', accuracy ' if v else 'accuracy ') + ' / '.join(x.lstrip() for x in acc) if acc else v
# weight and size on these pages are copied from other instruments (UT195, laser distance meters): not used
SITE_ERR = {'ut131-series', 'lm570r-i'}
def rows_of(p, model):
    d = {re.sub(' ', '', a): (a, b) for a, b in (p['models'].items() if p['models'] else [])}
    if model in d:
        a, rows = d[model]; ms = list(p['models'].keys())
    else:
        a, rows, ms = model, [], [model]
        for t in p.get('plain', []):
            if not t: continue
            h = t[0]
            for r in t:
                r = list(r.values()) if isinstance(r, dict) else r
                if len(r) >= 2 and r[0] != r[1] and not re.match(r'^(functions?|items?|specifications?|(technical|general) (specifications?|characteristics|features)|features|range|model)$', clean(r[0]), re.I): rows.append(['', r[0], '', cells(r)])
    o = []; seen = set()
    for s, par, rg, v in rows:
        par = clean(par).strip(' :')
        if p['slug'] == 'ut347a' and par.startswith('Hardness meas'): continue  # long table of test blocks, the accuracy is in extra_attrs.tsv
        if not par or SKIP.search(par) or (p['slug'] in SITE_ERR and re.search('weight|product size', par, re.I)): continue
        x = value(rg, v, a, ms); x = step(x) if x else x
        if x is None or (par, x) in seen: continue
        seen.add((par, x)); o.append([par, x])
    return a, ms, o
def sentences(t): return [x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[A-Z])', clean(t)) if x.strip()]
def keep(s, me, ms):
    n = [x for x in named(s) if x in {mk(y) for y in ms}]
    return not n or mk(me) in n
if __name__ == '__main__':
    out = {}; S = collections.OrderedDict()
    def add(kind, s):
        if s: S[(kind, s)] = S.get((kind, s), 0) + 1
    for l in open(f'{D}/match.tsv'):
        pid, model, how, hits, name = l.rstrip('\n').split('\t')
        if how != 'exact': continue
        H = [h.rsplit('=', 2) for h in hits.split(' ')]; k = H[0][0]; p = P[k]; m, ms, rows = rows_of(p, H[0][1])
        app = []; imgs = []
        for h in H:
            q = P[h[0]]
            for u in q['imgs']: imgs.append(list(u) + [h[0]])
            for u in q.get('app', []): app.append(list(u) + [h[0]])
        intro = [s for s in sentences(p['intro']) if not re.match(r'^Models? in|^This product is', s) and keep(s, m, ms)]
        feat = [clean(x) for x in p['features']]
        feat = [x for x in feat if x and keep(x, m, ms) and not re.match(r'^(Video|Certificates?|Features of|Note)', x, re.I)]
        out[pid] = dict(name=name, page=k, others=[h[0] for h in H[1:]], model=m, models=ms, title=clean(p['title']), disc=p['disc'], rows=rows, intro=intro, feat=feat, imgs=imgs, app=app, cat=p.get('cat'))
        for a, b in rows: add('p', a); add('v', b)
        for s in intro: add('i', s)
        for s in feat: add('f', s)
    json.dump(out, open(f'{D}/facts.json', 'w'), ensure_ascii=False, indent=1)
    open(f'{D}/strings.tsv', 'w').write(''.join(f'{k}\t{n}\t{s}\n' for (k, s), n in S.items()))
    c = collections.Counter(k for k, _ in S); print(len(out), 'cards', dict(c), 'chars', {k: sum(len(s) for q, s in S if q == k) for k in c})
    print('few rows:', sum(1 for v in out.values() if len(v['rows']) < 4), 'no intro:', sum(1 for v in out.values() if not v['intro']))
