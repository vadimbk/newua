#!/usr/bin/env python3
"""build.py <work dir> <dump.json>: dump.php output + use/out_*.tsv + the hand files -> content.json {pid: {desc: {2, 3}, del: [attribute ids], add: [[id, ru, uk]]}}
The purpose becomes a paragraph under its own subheading, the kit a list. A sentence of the text that already states the purpose moves under the subheading (both languages or none)."""
import collections, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + '/../lib', H]
from kit_purpose import *
import kit_fix as KF
W, DF = sys.argv[1:3]; D = json.load(open(DF)); norm = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(t)).replace('\u200b', '')).strip()
P = {}
fix = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1:] for l in open(H + '/use_fix.tsv')}
for n in range(4):
    I = [l.rstrip('\n').split('\t') for l in open('%s/use/in_%d.tsv' % (W, n))]; O = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1:] for l in open('%s/use/out_%d.tsv' % (W, n))}
    for i in I:
        v = fix.get(i[0]) or O[i[0]]; assert v[0] != '-', i
        P[clean(i[1]), clean(i[2])] = v
V = r'(?:предназнач|подход[ия]т|использу|применя|рассчитан|служ[иа]т|призначен|підход|використов|застосов|розрахован|слугу)'
CUE = re.compile(r'^(?:Для |%s|(?:Он|Она|Оно|Они|Він|Вона|Воно|Вони) (?:также |також |в основном )?%s|(?:[А-ЯІЇЄҐ][а-яёіїєґ\'-]+ )(?:[\w\'-]+ ){0,2}%s)' % (V, V, V), re.I)
NOT = re.compile(r'\bне |^\S+ (?:и|й|і|та) для |^кажд|^кожн|рукоят|ручк|руків|шаг |крок |корпус|жал[оа] |лезви|лез[оа] |покрыт|покрит|сняты|зняті|\d{4,}', re.I)
PRON = re.compile(r'^(?:Он|Она|Оно|Они|Его|Ее|Её|Их|Им|Ей|Ею|Ими|Также|Кроме|Это|Этот|Эта|Эти|Такой|Такая|Такие|При этом|Поэтому|Він|Вона|Воно|Вони|Його|Її|Їх|Йому|Нею|Ним|Ними|Також|Крім|Це|Цей|Ця|Ці|Такий|Така|Такі|Тому|Там|Тут|Здесь)\b')
STRIP = re.compile(r'^(?:Он|Она|Оно|Они|Він|Вона|Воно|Вони)(?: также| також)? (?=подход|предназнач|рассчит|использу|применя|служ|підход|признач|розрахов|використ|застос)')
words = lambda t: re.findall(r"[а-яёіїєґa-z']{4,}", t.lower())
def cov(v, s):
    V0, S0 = v, s; s = words(s); v = [w for w in words(v) if w not in ('работы', 'работ', 'роботи', 'робіт')]
    if set(re.findall(r'[A-Z]{1,3}-?\d+|\d+', V0)) - set(re.findall(r'[A-Z]{1,3}-?\d+|\d+', S0)): return False
    return bool(v) and all(any(x.startswith(w[:max(4, len(w) - 3)]) and len(x) <= len(w) + 3 for x in s) for w in v)
sent = lambda t: re.split(r'(?<=[.!?])\s+(?=[А-ЯЁІЇЄҐA-Z])', t)
paras = lambda t: [(m.start(1), m.end(1), m[1]) for m in re.finditer(r'<p>([^<]+)</p>', t)]
st = collections.Counter(); out = {}; log = open(W + '/moved.tsv', 'w')

def find(t, test):
    """(paragraph, sentence) of the only non-opening sentence that passes the test"""
    r = [(i, j) for i, (a, b, x) in enumerate(paras(t)) for j, s in enumerate(sent(x)) if (i or j) and test(s)]
    return r[0] if len(r) == 1 else None

def cut(t, i, j):
    a, b, x = paras(t)[i]; s = sent(x)
    if j + 1 < len(s) and PRON.match(s[j + 1]): return None
    m = s.pop(j); m2 = STRIP.sub('', m)
    if PRON.match(m2): return None
    m2 = m2[0].upper() + m2[1:]
    if s: return t[:a] + ' '.join(s) + t[b:], m2
    if i == 0: return None
    return re.sub(r'\n*<p></p>', '', t[:a] + t[b:], count=1), m2

for p, v in D.items():
    T = {l: html.unescape(v['desc'][l]) for l in ('2', '3')}; use = kit = None; dele = sorted({a[0] for a in v['attrs']}); add = []; K = {}
    if set(v['desc']) != {'2', '3'}: st['no text in one language'] += 1; continue
    A = collections.defaultdict(dict)
    for i, l, n, t in v['attrs']: A[n][str(l)] = t
    for n in sorted(A, key=lambda n: (n == 'В комплекте', n == 'Применение')):
        if is_use(n): use = use or (clean(A[n]['2']), clean(A[n]['3']))
        else: kit = kit or (A[n]['2'], A[n]['3'])
    if p == '7810932': use = ('для стяжных хомутов защитного чехла шарнира', 'для стяжних хомутів захисного чохла шарніра')
    U = {'2': '', '3': ''}
    if use:
        f = P.get(use) or ((use[0], use[1].replace('метала', 'металу')) if use[0].lower().startswith('для ') and use[1].lower().startswith('для ') else None)
        assert f, (p, use)
        f = (re.sub(r'\bметала\b', 'металла', f[0]), f[1]); cyn = v['brand'] == 'Cynel'
        if cyn:   # the texts of 2026-12-21 name the purpose in up to two sentences, the attribute only said "for a soldering iron"
            for _ in range(2):
                c = re.compile(r'(?:подход\w+|удоб\w+|рассчитан\w*|предназнач\w+|використ\w+|підход\w+|зручн\w+|признач\w+) для (?!больш|більш)')
                a, b = find(T['2'], c.search), find(T['3'], c.search)
                if not a: a = next(((i, j) for i, (_a, _b, x) in enumerate(paras(T['2'])) for j, s in enumerate(sent(x)) if (i or j) and c.search(s)), None); b = next(((i, j) for i, (_a, _b, x) in enumerate(paras(T['3'])) for j, s in enumerate(sent(x)) if (i or j) and c.search(s)), None)
                if not a or a != b: break
                r, u = cut(T['2'], *a), cut(T['3'], *b)
                if not r or not u: break
                T = {'2': r[0], '3': u[0]}; U = {'2': (r[1] + ' ' + U['2']).strip() if a[0] else (U['2'] + ' ' + r[1]).strip(), '3': (u[1] + ' ' + U['3']).strip() if a[0] else (U['3'] + ' ' + u[1]).strip()}; st['Cynel sentence moved'] += 1
        else:
            a = find(T['2'], lambda s: CUE.search(s) and not NOT.search(s) and cov(use[0], s)); b = find(T['3'], lambda s: CUE.search(s) and not NOT.search(s) and cov(use[1], s))
            if a and a == b and len(paras(T['2'])) == len(paras(T['3'])):
                r, u = cut(T['2'], *a), cut(T['3'], *b)
                if r and u: T = {'2': r[0], '3': u[0]}; U = {'2': r[1], '3': u[1]}; st['sentence moved'] += 1; log.write('%s\t%s\t%s\t%s\n' % (p, use[0], r[1], u[1]))
        if cyn and U['2'].startswith('Диаметр'): U = {l: use_text(f[int(l) - 2], l, v['name'][l]) + ' ' + U[l] for l in '23'}
        if not U['2']: U = {l: use_text(f[int(l) - 2], l, v['name'][l]) for l in ('2', '3')}; st['sentence from the attribute'] += 1
        if is_use('назначение') and use[0].startswith('усилие удара'): add.append([664, 'Усилие удара: Hi 178 Н, Low 133 Н', 'Зусилля удару: Hi 178 Н, Low 133 Н'])
    if kit and re.fullmatch(r'(?:(?:Sn|Pb|Ag|Cu|олово|свинец|серебро) [\d.]+%(?:, )?)+', norm(kit[0])) and re.match(r'припой', v['name']['2'], re.I):   # the alloy of a solder was stored as its kit
        x = norm(kit[0]); [x := x.replace(a, b) for a, b in (('олово', 'Sn'), ('свинец', 'Pb'), ('серебро', 'Ag'))]; x = 'Sn 63%, Pb 37%' if x == 'Sn 63%' else x
        add.append([2014, x, x, 'ifnone']); st['alloy to an attribute'] += 1
    elif p in KF.FIX: K = dict(zip('23', KF.FIX[p])) if KF.FIX[p] else {}
    elif kit:
        for l, t in zip('23', kit):
            t = norm(t)
            for x, y in KF.TEXT: t = t.replace(x, y)
            if p in KF.KEYS or p in KF.SIZES: K[l] = [{'2': 'Ключи ', '3': 'Ключі '}[l] + t]
            elif p in KF.SPLIT_SIZES: K[l] = [{'2': 'Отвертка ', '3': 'Викрутка '}[l] + x.strip() for x in t.split(';')]
            else: K[l] = kit_items(t)
    if K: assert len(K['2']) == len(K['3']) > 0, (p, K); st['kit'] += 1; st['kit heading was there'] += has_block(T['2'], '2', 1)
    if use: st['purpose heading was there'] += has_block(T['2'], '2', 0)
    if p in KF.CUT:
        for l in '23':
            f = re.findall(KF.CUT[p], T[l], re.S); assert len(f) == 1, (p, l, len(f), T[l][-700:])
            if p in KF.JOIN: K[l] = K[l] + [re.sub('<[^>]+>', '', x).strip() for x in re.findall(r'<li>(.*?)</li>', f[0], re.S)]
            T[l] = re.sub(KF.CUT[p], lambda m: KF.PUT.get(p, ''), T[l], flags=re.S)
        st['old kit block replaced'] += 1
    N = {l: add_blocks(T[l], l, U[l], K.get(l, ())) for l in '23'}
    for l in '23':
        assert N[l].count('<p>') == N[l].count('</p>') and N[l].count('<ul') == N[l].count('</ul>') and N[l].count('<li') == N[l].count('</li>') or html.unescape(v['desc'][l]).count('<p') != html.unescape(v['desc'][l]).count('</p>') or st.update(['tags uneven']) is None
    out[p] = {'desc': N, 'del': dele, 'add': add}
json.dump(out, open(W + '/content.json', 'w'), ensure_ascii=False); print(len(out), 'cards', dict(st))
