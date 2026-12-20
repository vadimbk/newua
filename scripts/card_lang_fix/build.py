#!/usr/bin/env python3
"""Plan the language fix: decide per field what is wrong, cut texts into segments, collect unique units to translate.
Output: data/plan.json {key "id/lang": {field: {...}}}, data/units.json [{"id","dir","kind","text"}]
Run after export of all_prod.jsonl. Nothing is written to the database."""
import json, re, html, collections, sys, os
from lang import *
BLOCK = r'(?:p|li|ul|ol|dl|dt|dd|td|th|tr|table|tbody|thead|tfoot|caption|colgroup|col|div|section|article|h[1-6]|hr|iframe|blockquote|figure|figcaption|center|pre|script|style|video|source|object|embed|param|button|input|form|label|fieldset|legend|details|summary|main|header|footer|nav)'
SPLIT = re.compile(r'(<!--.*?-->|<style\b.*?</style>|<script\b.*?</script>|</?' + BLOCK + r'\b[^>]*>)', re.S | re.I)
TAG = re.compile(r'<[^>]+>')
CYR = re.compile('[а-яіїєґё]{2}', re.I)
EDGE = re.compile(r'(?:\s|&nbsp;)+|<br\s*/?>|<img\b[^>]*>')
def cut(h):
    """list of (kind, text): kind 'x' = leave as is, 's' = segment text to translate"""
    out = []
    for part in SPLIT.split(h):
        if not part: continue
        if SPLIT.fullmatch(part) or not CYR.search(html.unescape(TAG.sub(' ', part))): out.append(('x', part)); continue
        toks = list(EDGE.finditer(part)); a, b = 0, len(part)
        for t in toks:
            if t.start() != a: break
            a = t.end()
        for t in reversed(toks):
            if t.end() != b or t.start() < a: break
            b = t.start()
        if a: out.append(('x', part[:a]))
        out.append(('s', part[a:b]))
        if b < len(part): out.append(('x', part[b:]))
    return out
def compact(s):
    """inline tags -> bare names, text normalised; returns (text, tag list)"""
    tags = TAG.findall(s)
    def mk(t):
        n = re.match(r'</?\s*([a-zA-Z0-9:]+)', t).group(1).lower()
        return '</%s>' % n if t.startswith('</') else '<%s>' % n
    o = ''
    for x in re.split(r'(<[^>]+>)', s):
        o += mk(x) if TAG.fullmatch(x) and re.match(r'</?\s*[a-zA-Z]', x) else html.escape(html.unescape(x).replace('\u00a0', ' '), quote=False)
    return re.sub(r'\s+', ' ', o).strip(), tags
ALT = re.compile(r'\b(alt|title)="([^"]*)"', re.I)
def main():
    m = load(); P = {}; units = {(u['dir'], u['kind'], u['text']): u for u in json.load(open(D + 'units1.json'))}; top = [max(u['id'] for u in units.values())]; stat = collections.Counter()
    R = collections.defaultdict(dict)
    for l in open(D + 'all_prod.jsonl', encoding='utf8'):
        r = json.loads(l); R[str(r['i'])][str(r['l'])] = r
    lsname = {k: v for k, v in json.load(open(D + 'ls.json'))['desc'].items()}
    def unit(d, kind, t):
        t = cyrfix(t)
        k = (d, kind, t)
        if k not in units: top[0] += 1; units[k] = {'id': top[0], 'dir': d, 'kind': kind, 'text': t}
        return units[k]['id']
    # names/metas with rare foreign words reported by another scan (word list per product)
    FW = {}
    if os.path.exists(D + 'uk_mixed_words.tsv'):
        for r in (l.rstrip('\n').split('\t') for l in open(D + 'uk_mixed_words.tsv', encoding='utf8')):
            if r[0].isdigit(): FW[r[0]] = {w.lower(): 'ru' for w in re.findall(r"[^\s,;]+", r[3])}
    for i, two in R.items():
        for L in '23':
            if L not in two or ('5' and str(5 - int(L)) not in two): continue
            me, ot = two[L], two[str(5 - int(L))]
            bi = 0 if L == '3' else 1; d = 'uk' if L == '3' else 'ru'
            mm = {**FW[i], **{}} if L == '3' and i in FW else None
            base = lambda t: (lambda s: (s[bi], s[1 - bi]))(score(txt(t), m))
            sc = base if mm is None else (lambda t: (base(t)[0] + sum(w in mm for w in words(txt(t))), base(t)[1]))
            e = {}
            for f in 'ntm':
                b, g = sc(me[f])
                if b: e[f] = {'old': me[f], 'b': b, 'g': g}
            scx, sc = sc, base; b, g = sc(me['d'])
            own = cut(me['d']) if b else []
            segbad = [x for k, x in own if k == 's' and (lambda s: s[0] >= 1 and s[0] > s[1])(sc(x))]
            letters = len((RU if L == '3' else UK).findall(txt(me['d'])))
            if b > g and (b >= 2 or letters): mode = 'full'
            elif segbad: mode = 'part'; stat['desc part weak L' + L] += 1 if sum(sc(x)[0] for x in segbad) < 3 and letters < 5 else 0
            else: mode = None
            bl = RU if L == '3' else UK
            mixed = [x for k, x in own if k == 's' and len(bl.findall(txt(x))) >= 4 and sc(x)[0] >= 6]
            if mode != 'full' and mixed: mode = 'part'
            if mode:
                ob, og = (lambda s: (s[bi], s[1 - bi]))(score(txt(ot['d']), m))  # other language field: ob = its right words
                src, sh = 'own', me['d']
                if mode == 'full' and ob > og and len(txt(ot['d'])) >= .6 * len(txt(me['d'])): src, sh = 'other', ot['d']
                if mode == 'part' and ob > og and any(sc(x)[1] >= sc(x)[0] for x in mixed) and len(txt(ot['d'])) >= .7 * len(txt(me['d'])): mode, src, sh = 'full', 'other', ot['d']
                if mode == 'full' and og > ob and letters:  # both fields hold the other language: swap
                    e['d'] = {'mode': 'swap', 'src': 'other', 'segs': [['x', ot['d']]], 'b': b, 'g': g, 'other_ok': False}; stat['swap'] += 1; P[i + '/' + L] = e; sh = None
                segs = []; pieces = cut(sh) if sh is not None else []
                for k, x in pieces:
                    if k == 'x': segs.append(['x', x]); continue
                    if mode == 'part':
                        s = sc(x)
                        if not (s[0] >= 1 and s[0] > s[1]): segs.append(['x', x]); continue
                    t, tags = compact(x); segs.append(['s', unit(d, 'seg', t), tags])
                if sh is not None: e['d'] = {'mode': mode, 'src': src, 'segs': segs, 'b': b, 'g': g, 'other_ok': ob > og}
                stat['desc L%s %s src=%s other_ok=%s st=%s' % (L, mode, src, ob > og, me['s'])] += 1
            sc = scx
            if 'n' in e:
                ln = lsname.get(i + '/' + L, {}).get('name')
                if ln and ln != me['n'] and not sc(ln)[0]: e['n']['new'] = ln
                for f in 'tm':
                    if f not in e and html.unescape(me['n']) in html.unescape(me[f]): e[f] = {'old': me[f], 'b': 0, 'g': 0}
            for f in 'tm':
                if f not in e: continue
                t = html.unescape(me[f]); nm = html.unescape(me['n']).strip()
                t2 = t.replace(nm, 'XNAMEX', 1) if nm and nm in t else t
                price = re.search(r'(?<= за )\d[\d ]*(?= грн)', t2)
                if price: t2 = t2[:price.start()] + 'XPRICEX' + t2[price.end():]
                e[f].update(tpl=t2, price=price.group(0) if price else None)
                cutp = re.search(r'\s*-?\s*(?:по выгодной цене|купить по лучшей цене|за вигідною ціною|купити за найкращою ціною|- купить|- купити)', t2)
                parts = [('name', t2[:cutp.start()]), ('meta', t2[cutp.start():])] if cutp and cutp.start() else [('meta' if 'XNAMEX' in t2 else 'name', t2)]
                pl = []
                for kd, x in parts:
                    z = re.match(r'(\s*)(.*?)(\s*(?:\|\s*\d*\s*)?)$', x, re.S)
                    if z.group(2) != 'XNAMEX' and sc(z.group(2))[0]: pl.append([z.group(1), unit(d, kd, z.group(2)), z.group(3)])
                    else: pl.append([x, None, ''])
                e[f]['parts'] = pl
            for f in 'ntm':
                if f in e: stat['%s L%s' % (f, L)] += 1
            if e: P[i + '/' + L] = e
    A = json.load(open(D + 'alt.json'))
    for k, e in P.items():
        L = k[-1]; d = 'uk' if L == '3' else 'ru'; bi = 0 if L == '3' else 1
        for x in e.get('d', {}).get('segs', []):
            for t in TAG.findall(x[1] if x[0] == 'x' else ''.join(x[2])):
                for a in re.findall(r'\b(?:alt|title)="([^"]*)"', t):
                    v = html.unescape(a).strip(); s = score(v, m)
                    if s[bi] > s[1 - bi] and d + '|' + v not in A: A[d + '|' + v] = unit(d, 'alt', v)
    json.dump(A, open(D + 'alt.json', 'w'), ensure_ascii=False)
    # names are units; metas are rebuilt later from name + template
    for k, e in P.items():
        if 'n' in e and 'new' not in e['n']: e['n']['unit'] = unit('uk' if k.endswith('3') else 'ru', 'name', html.unescape(e['n']['old']).strip())
    json.dump(P, open(D + 'plan.json', 'w'), ensure_ascii=False); U = list(units.values()); json.dump(U, open(D + 'units.json', 'w'), ensure_ascii=False)
    for k, v in sorted(stat.items()): print(v, k)
    for d in ('uk', 'ru'):
        for kd in ('seg', 'name', 'meta'): s = [u['text'] for u in U if u['dir'] == d and u['kind'] == kd]; print(d, kd, len(s), 'chars', sum(map(len, s)))
    print('cards', len({k.split('/')[0] for k in P}))
if __name__ == '__main__': main()
