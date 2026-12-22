#!/usr/bin/env python3
"""text_jobs.py <out dir> <texts per part> <work dir> ..: series.json + attrs_final.json (or maker_attrs.json) -> txt/part_NN.txt with all facts of every series, txt/index.json: S number -> work, cards, tokens.
Every series gets one text, once. --test=N writes only a spread sample to part_test.txt."""
import collections, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.argv, OPT = [a for a in sys.argv if a[:2] != '--'], {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv if a[:2] == '--'}
OUT, N = sys.argv[1], int(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
CF = dict(l.split('\t') for l in open(H + '/code_fix.tsv').read().split('\n') if l); FIXED = lambda p: CF.get(str(p.get('product_id')))  # spare parts and cards with a foreign code in upc
def code(p):
    if FIXED(p): return FIXED(p)
    n = re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip(); m = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z-]*)', p['upc']) or re.search(r'Y[TG]-(\d[\dA-Z-]*)', p['name'].get('2', '')); return n if re.fullmatch(r'\d{4,6}', n) else re.sub(r'\s', '', m.group(0)) if m else n
plain = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(s or '')))).strip()
SKIP = re.compile(r'^(Уровень (звуков|вибрац)|DIN$|Стандарт$|Толщина (накидной|рожковой)|Ширина (накидной|рожковой)|Диаметр головки со|Дополнительные характеристики)')
FIRST = ['Размер головки, мм', 'Размер ключа, мм', 'Размер держателя инструмента', 'Присоединительный квадрат', 'Размер наконечника', 'Диаметр, мм', 'Размер', 'Общая длина, мм', 'Длина, мм', 'Рабочая длина, мм', 'Длина рабочей части, мм', 'Ширина, мм', 'Зернистость', 'Рост', 'Цвет', 'Вес']
rank = lambda k: next((i for i, f in enumerate(FIRST) if k.startswith(f)), 50)
B = []; IX = {}; n = 0
for W in sys.argv[3:]:
    A = json.load(open(W + '/before_ls_dump.json')); T = json.load(open(W + '/toya.json')); C = json.load(open(W + '/catalog.json')); X = json.load(open(W + ('/attrs_final.json' if os.path.exists(W + '/attrs_final.json') else '/maker_attrs.json')))
    for s in json.load(open(W + '/series.json')):
        n += 1; L = s['cards']; o = next((T.get(code(A[i])) or C.get(code(A[i])) for i in L if code(A[i]) in T or code(A[i]) in C), None)
        at = [{a[0]: a for a in (X.get(i) or X.get(code(A[i])) or [])} for i in L]; al = collections.Counter(k for a in at for k in a); same = []; dif = []
        for k, c in al.items():
            if SKIP.match(k): continue
            v = [a[k][2] for a in at if k in a]
            if c == len(L) and len(set(v)) == 1: same.append('%s: %s' % (k, v[0][:220]))
            elif c == len(L) and max(map(len, v)) < 45: dif.append((rank(k), k, list(dict.fromkeys(v))))
        dif = sorted(dif)[:6] if len(L) > 1 else []
        br = 'YATO' if 'yato' in W else collections.Counter(b for i in L for b in re.findall(r'YATO|VOREL|STHOR|FLO|FALA|LUND', plain(A[i]['name'].get('2')).upper())).most_common(1); br = br if isinstance(br, str) else br[0][0] if br else 'YATO' if all(A[i].get('manufacturer_id') == '17' for i in L) else 'VOREL'  # work dirs of other names: the brand of the names, manufacturer 17 = YATO
        t = [x for x in (o['text'] if o else []) if not re.search(r'pim\.toya|^\S+: |Dane techniczne|Szczegółowe dane', x)]; t = ' / '.join(t)[:1000 if len(L) < 4 else 800]
        B.append((n, '### S%d\nBRAND: %s\nTYPE: %s\nCARDS: %d\nMAKER: %s\nSAME: %s\nDIFFER: %s\nOLD: %s\nNAMES: %s\n' % (n, br, (o['crumbs'][-1] if o else plain(A[L[0]]['name'].get('2'))) if len(L) == 1 else s['title'], len(L), t, '; '.join(same)[:900],
            '; '.join('{%d} %s = %s' % (j + 1, k, ' / '.join(v[:5])) for j, (r, k, v) in enumerate(dif)), plain(A[L[0]]['desc'].get('2'))[:350 if len(L) == 1 else 200], ' | '.join(plain(A[i]['name'].get('2')) for i in L[::max(1, len(L) // 3)][:3]))))
        IX['S%d' % n] = dict(work=W, cards=L, tokens=[k for r, k, v in dif], brand=br)
if 'test' in OPT:
    k = int(OPT['test']); open(OUT + '/part_test.txt', 'w').write('\n'.join(b for i, b in B[::max(1, len(B) // k)][:k])); print('test', k)
else:
    json.dump(IX, open(OUT + '/index.json', 'w'), ensure_ascii=False); q = [B[i:i + N] for i in range(0, len(B), N)]
    for i, x in enumerate(q): open('%s/part_%02d.txt' % (OUT, i + 1), 'w').write('\n'.join(b for _, b in x))
    print(len(B), 'texts in', len(q), 'parts, characters', sum(len(b) for _, b in B))
