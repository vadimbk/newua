#!/usr/bin/env python3
"""short_prompts.py <data dir> <pass dir>: prompts for the short descriptions (RU text under 500 characters): current prose, attributes, the maker's
intro, neighbour models with the attributes that differ. -> txt/tr_in_NN.txt, answers are read by short_apply.py."""
import json, re, sys, html, os, collections, glob
D, PD = sys.argv[1:3]; A = json.load(open(f'{PD}/cards_ls.json')); F = json.load(open(f'{D}/facts.json')); S = json.load(open(f'{D}/txt/ids.json'))
un = lambda t: re.sub(r'\s+', ' ', html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', t)))).strip()
def model(p):
    n = un(A[p]['d']['2']['name']); m = re.findall(r'\(?\b((?:UTi?|LM|UPO|MSO|UDP|USG|UTG|UTD|UTP|UTL|UTS|UAP|UT-?)[ -]?[A-Z]{0,2}\d[\w+\-/]*)', n); m = [x.replace('UTM ', '') for x in m]; return m[-1].upper().replace('-', '').replace(' ', '') if m else ''
M = {p: model(p) for p in A}; SKIP = re.compile(r'Страна|Гарантия|Комплектация|Вес|Габарит|Размер|Источник пит|^Питание|Дополнительные|Тип$|Температура хран|Сертиф|Разрядность дисп|Объем уп')
def at(p): return {v['2'][0].strip(): v['2'][1].strip() for v in (A[p]['a'] or {}).values() if '2' in v}
NUM = lambda t: sorted(set(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(\d)[.,]0+(?!\d)', r'\1', t.replace(',', '.')))))
def rows(p): return {re.sub(r'\s*\(.*', '', a).lower() for a, _ in F[p]['rows']} if p in F else set()
def near(p):
    m = re.match(r'([A-Z]+)(\d+)', M[p]); o = []
    if not m: return o
    for q in A:
        k = re.match(r'([A-Z]+)(\d+)', M[q])
        if q == p or not k or M[q] == M[p] or k.group(1) != m.group(1): continue
        same = F.get(q, {}).get('page') == F.get(p, {}).get('page') and p in F
        d = abs(int(k.group(2)) - int(m.group(2)))
        if same or k.group(2) == m.group(2) or d <= 2 and len(k.group(2)) == len(m.group(2)): o.append((not same, d, M[q], q))
    o.sort(); seen = set(); r = []
    for _, _, n, q in o:
        if n in seen: continue
        seen.add(n); a, b = at(p), at(q); df = [f'{k}: {b[k][:60]} (this card: {a[k][:60]})' for k in a if k in b and not SKIP.search(k) and NUM(a[k]) != NUM(b[k]) and NUM(a[k]) and NUM(b[k])][:5]
        if q in F and p in F and F[q]['page'] == F[p]['page']:
            x, y = rows(p), rows(q); pl = [z for z in x - y if len(z) < 40][:6]; mi = [z for z in y - x if len(z) < 40][:6]
            if pl: df.append('only this card has: ' + ', '.join(sorted(pl)))
            if mi: df.append('this card has no: ' + ', '.join(sorted(mi)))
        if df: r.append(f'{n}: ' + '; '.join(df))
        if len(r) == 2: break
    return r
RULES = open(os.path.dirname(os.path.abspath(__file__)) + '/short_rules.txt').read()
have = set()
for f in glob.glob(f'{D}/txt/ok.json'): have = set(json.load(open(f)))
B = []; G = collections.defaultdict(list)
for p in S:
    if p in have: continue
    f = F.get(p, {}); d = html.unescape(A[p]['d']['2']['description']); li = [un(x) for x in re.findall(r'<li[^>]*>(.*?)</li>', d, re.S)]; pr = un(re.sub(r'<(ul|ol)\b.*?</\1>', ' ', d, flags=re.S))
    a = at(p); acc = not re.search('ультиметр|лещи|сциллограф|енератор|етр|естер|етектор|блок пит|Блок пит|арат|ровень|рибор|ндоскоп|епловизор|нализатор|ахометр|агрузка|искатель|алибратор|Счетчик|счетчик', un(A[p]['d']['2']['name'])) or re.match(r'^(Щуп|Провод|Измерительн\w+ (щуп|зажим)|Комплект|Термопара|Зонд)', un(A[p]['d']['2']['name']))
    x = [f'### {p}', f'NAME RU: {un(A[p]["d"]["2"]["name"])}', f'NAME UK: {un(A[p]["d"]["3"]["name"])}', f'SIZE: {"350-600" if acc else "600-900"}', f'CURRENT TEXT: {pr[:520]}']
    if li: x.append('BULLETS THAT STAY UNDER THE TEXT: ' + '; '.join(li)[:420])
    x.append('ATTRIBUTES: ' + '; '.join(f'{k}: {v[:80]}' for k, v in a.items() if not re.search('Страна|Гарантия', k))[:1500])
    if f.get('intro'): x.append('MAKER: ' + ' '.join(s for s in f['intro'] if not s.startswith('Model'))[:700])
    n = near(p)
    if n: x.append('NEIGHBOURS: ' + ' || '.join(n)[:700])
    B.append((p, '\n'.join(x)))
for f in glob.glob(f'{D}/txt/tr_in_*.txt'): os.remove(f)
k = 0
for i in range(0, len(B), 9):
    k += 1; open(f'{D}/txt/tr_in_{k:02d}.txt', 'w').write(RULES + '\n\n'.join(x for _, x in B[i:i + 9]) + '\n')
print(len(B), 'cards', k, 'files', sum(len(x) for _, x in B), 'chars', 'with neighbours', sum('NEIGHBOURS' in x for _, x in B))
