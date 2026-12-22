#!/usr/bin/env python3
"""text_jobs.py <work dir> <parts>: blocks of facts for the text agents. One block = a family (cards with the same maker feature list, or the same name
skeleton when there is no maker page): texts/series.json {G: [pid]}, texts/part<k>/in.txt. Dropped maker rows: "assembled" sizes (they are the
packing), piece count and single/set (wrong on single tools), broken values, bar code."""
import collections as C, html, json, os, re, sys
W = sys.argv[1]; N = int(sys.argv[2]); L = lambda f: json.load(open(W + '/' + f)) if os.path.exists(W + '/' + f) else {}
D, H, P, DL, RZ, NEAR = L('before_ls_dump.json'), L('hit_all.json'), L('pages.json'), L('dealers.json'), L('rozetka.json'), L('near.json')
BADP = re.compile(r'зібраного|Assembled|zmontowanego|Assemblé|Штрих|Barcode|kreskowy|barres|Кількість штук|Piece Count|Liczba sztuk|Nombre de pi|Індивідуальний|Individual|Pojedyncze|Individuel|^$', re.I)
def pages(p):
    v = {k: P.get(k + '_' + u.split('/')[5].lower()) for k, u in H.get(p, {}).items()}; return {k: q for k, q in v.items() if q}
def old(p):
    d = re.sub(r'<style.*?</style>', ' ', D[p]['desc']['2'], flags=re.S); d = re.sub(r'(?i)</?(li|p|h\d|br|div|tr|ul)[^>]*>', ' ¦ ', d)
    d = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', d))); d = re.sub(r'(\s*¦\s*)+', ' ¦ ', d).strip(' ¦'); return d
def props(q): return '; '.join('%s: %s' % (n, v) for n, v in q['props'] if not BADP.search(n) and 'object Object' not in v and 'metric_uom' not in v)
F = C.defaultdict(list)
for p, c in D.items():
    v = pages(p); q = next((v[k] for k in ('uk', 'ua', 'pl', 'fr') if k in v), None)
    if q and q['bullets']: key = ('M',) + tuple(q['bullets'][:6]) + ((c['cats'] or [''])[-1], next((x for n, x in q['props'] if re.match(r'Тип продукту|Product Type|Typ produktu|Type de produit', n)), ''), ' '.join(re.findall(r'[а-яё]{4,}', c['name']['2'].lower())[:1]))   # the first word: one feature list may stand on different tools
    else:
        n = c['name']['2'].replace(c['mpn'] or '~~', ' '); n = re.sub(r'(?i)stanley|fatmax|["®™]|\b[a-z]{2,5}\d[\w-]*|\b\d-\d\d-\d{3}\b', ' ', n); w = re.findall(r'[А-Яа-яЁё]{3,}', n.lower())[:4]
        key = ('N', (c['cats'] or [''])[-1]) + tuple(w)
    F[key].append(p)
fam = []
for k, v in F.items(): fam += [(k[0], (D[v[0]]['cats'] or [''])[-1], v[i:i + 12]) for i in range(0, len(v), 12)]
fam.sort(key=lambda x: (x[1], int(x[2][0])))   # one agent gets whole categories: the same terms for the same tools
S = {}; B = []
for i, (t, cat, ps) in enumerate(fam):
    g = 'G%d' % (i + 1); S[g] = ps; b = ['### %s | category: %s | cards: %d' % (g, cat, len(ps))]; v = pages(ps[0])
    for k in ('uk', 'ua') if 'uk' in v or 'ua' in v else [x for x in ('pl', 'fr') if x in v][:1]:
        if k in v: b.append('MAKER_%s: %s. %s ¦ %s' % (k.upper().replace('UK', 'EN'), v[k]['name'], v[k]['desc'][:600], ' ¦ '.join(v[k]['bullets'])[:900]))
    for p in ps:
        c = D[p]; v = pages(p); q = next((v[k] for k in ('uk', 'ua', 'pl', 'fr') if k in v), None); s = ['%s = %s' % (p, c['name']['2'])]
        if q:
            s.append('maker: %s | %s' % (q['name'], props(q))); inc = [x for x in q['includes'] if len(x) < 160]
            if len(inc) > 1 or (inc and not re.match(r'\(1\)', inc[0])): s.append('includes: ' + ' ¦ '.join(inc)[:900])
            if p != ps[0] and q['desc'][:80] not in b[1 if len(b) > 1 else 0]: s.append('maker_desc: ' + q['desc'][:300])
        elif p in NEAR:
            a = sorted(NEAR[p])[0]; s.append('NOTE: maker sells the same tool in another packing as %s (%s)' % (a, list(NEAR[p][a].values())[0].rsplit('/', 1)[1]))
        for r in RZ.get(p, [])[:1]: s.append('dealer: %s | %s' % (r['title'], '; '.join('%s: %s' % (a, x[:200]) for a, x in r['specs'] if not re.search(r'Гарант|Країна', a))[:700]))
        for r in DL.get(p, [])[:1]:
            if p not in RZ: s.append('dealer: %s | %s' % (r['name'], ' '.join(str(x) for x in r['specs'])[:500]))
        o = old(p); s.append('old: ' + (o[:900] if len(ps) < 4 else o[:600])); b.append('- ' + '\n    '.join(s))
    B.append('\n'.join(b))
os.makedirs(W + '/texts', exist_ok=True); json.dump(S, open(W + '/texts/series.json', 'w'), indent=0)
# families with a maker page -> parts m01.. (facts complete first), the others -> parts n01..; argv: <work dir> <maker parts> <other parts>
part = {}
for kind, n in (('M', N), ('N', int(sys.argv[3]))):
    ix = [i for i, f in enumerate(fam) if f[0] == kind]; w = lambda i: 300 + 130 * len(fam[i][2]); tot = sum(map(w, ix)); acc = 0
    for i in ix: part.setdefault('%s%02d' % (kind.lower(), min(n - 1, int(acc * n / tot)) + 1), []).append(B[i]); acc += w(i)
for k, x in part.items():
    if len(sys.argv) > 4 and not k.startswith(sys.argv[4]): continue
    d = '%s/texts/part_%s' % (W, k); os.makedirs(d, exist_ok=True); open(d + '/in.txt', 'w').write('\n\n'.join(x) + '\n')
print(len(D), 'cards', len(B), 'families', {k: (len(x), sum(b.count('\n- ') for b in x), sum(map(len, x)) // 1000) for k, x in part.items()})
