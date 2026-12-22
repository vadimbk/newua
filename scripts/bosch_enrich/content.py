#!/usr/bin/env python3
"""content.py <work dir>: content.json for bosch_enrich.php (copy of toya_enrich.php): pid -> {desc: {2, 3}, attrs: [[RU, UK, ru, uk(, 'ext')]], del: [], main, extra}.
Text: <p>R1</p><p>R2</p>, <h2>Особенности</h2><ul>RF</ul>, <h2>Назначение</h2><p>RP</p>, <h2>Комплектация</h2><ul>kit</ul> (UK the same).
Kit: the Bosch kit of the article in both languages (page pairs, kit_tr.tsv), else our old kit list; never the kit of another article.
Attributes: attrs.json (Bosch tables) or none_attrs.tsv (cards without any Bosch page); a name on fewer than 3 Bosch cards is a row of the
group "Дополнительные характеристики" ('ext'). NOMAKER: a page that turned out to be another product."""
import collections, html, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(W + '/facts.json')); A = json.load(open(W + '/attrs.json')); O = json.load(open(W + '/old.json')); P = json.load(open(W + '/pairs.json'))
S = json.load(open(W + '/texts/series.json')); PH = json.load(open(W + '/photos_final.json'))
NOMAKER = {'901637': 'de page 0602494007 = INDUSTRIAL 16-pack GAL 12V-40, our card is GAL 1230 CV'}
T = {}
for k in range(1, 7):
    for l in open('%s/texts/part%d/out.tsv' % (W, k)):
        r = l.rstrip('\n').split('\t'); T[r[0]] = r
PID2G = {p: g for g, ps in S.items() for p in ps}
KT = {}
for l in open(H + '/kit_tr.tsv'):
    if l.startswith('#'): continue
    x = l.rstrip('\n').split('\t'); KT[x[0]] = (x[1], x[2])
# kit pairs by position on the RU and UK pages are not used: Bosch lists the same items in another order on the two pages
NONE = collections.defaultdict(list)
for l in open(H + '/none_attrs.tsv'):
    if l.startswith('#') or not l.strip(): continue
    x = l.rstrip('\n').split('\t'); NONE[x[0]].append(x[1:5])
def esc(s): return html.escape(s, quote=False)
def kit_clean(s):
    s = re.sub(r'\s*(Номер заказа|Номер замовлення|Номер для заказа|Код для заказа|Part Number|Номер изделия|номер виробу|номер изделия)\s*:?\s*([0-9A-Z][0-9A-Z ]{6,}[0-9A-Z])\s*$', r' (\2)', s, flags=re.I)
    return re.sub(r'\s+', ' ', s).strip(' ;,.')
def kit(pid, f):
    U, R = f['uk'], f['ru']
    if pid not in NOMAKER and f.get('base') != 'inherit':
        ku = U['kit'] if U else []; kr = R['kit'] if R else []
        if ku and kr and len(ku) == len(kr): return [kit_clean(x) for x in kr], [kit_clean(x) for x in ku]
        src = ku or kr
        if src and not all(x in KT for x in src): MISS.update(x for x in src if x not in KT)
        if src and all(x in KT for x in src):
            return [kit_clean(KT[x][0]) for x in src], [kit_clean(KT[x][1]) for x in src]
        if not src and f['other'] and f['other'][0]['kit'] and all(x in KT or x in OTD for x in f['other'][0]['kit']):
            return [kit_clean((KT.get(x) or OTD[x])[0]) for x in f['other'][0]['kit']], [kit_clean((KT.get(x) or OTD[x])[1]) for x in f['other'][0]['kit']]
    kr, ku = O[pid]['2']['kit'], O[pid]['3']['kit']   # our old kit list
    def tool_line(x):   # the tool itself with the old figures of the name ("Перфоратор SDS+, 850 Вт, ... BOSCH") -> the parts without figures
        if not re.search(r'bosch', x, re.I): return x
        parts = [q.strip() for q in re.split(r',\s', x) if not re.search(r'\d+(?:[.,]\d+)?\s*(?:Вт|кВт|Дж|об|уд|В\b|мм|м\b|кг|л\b|Ач|А\*ч|°)', q)]
        y = re.sub(r'\s*\([0-9A-Z]{10}\)', '', ' '.join(parts)); y = re.sub(r'\bBOSCH\b', 'Bosch', y)
        return re.sub(r'\s+', ' ', y).strip() or x
    if kr and ku: return [kit_clean(tool_line(x)) for x in kr], [kit_clean(tool_line(x)) for x in ku]
    return [], []
MISS = set(); OTD = {}
for l in open(H + '/other_tr.tsv'):
    if l.startswith('#'): continue
    x = l.rstrip('\n').split('\t')
    if len(x) >= 3: OTD[x[0]] = (x[1], x[2])
def desc(r1, r2, feats, purpose, kits, lang):
    h = {'2': ('Особенности', 'Назначение', 'Комплектация'), '3': ('Особливості', 'Призначення', 'Комплектація')}[lang]
    out = '<p>%s</p>\n<p>%s</p>' % (esc(r1), esc(r2)) if r2 and r2 != '-' else '<p>%s</p>' % esc(r1)
    items = [x.strip() for x in feats.split(' | ') if x.strip()]
    if items: out += '\n<h2>%s</h2>\n<ul>\n%s\n</ul>' % (h[0], '\n'.join('<li>%s</li>' % esc(x) for x in items))
    if purpose and purpose != '-': out += '\n<h2>%s</h2>\n<p>%s</p>' % (h[1], esc(purpose))
    if kits: out += '\n<h2>%s</h2>\n<ul>\n%s\n</ul>' % (h[2], '\n'.join('<li>%s</li>' % esc(x) for x in kits))
    return out
DROP = set()
# values set from the official Bosch materials where the table of one page is cut (2026-12-22, his "расхождения правим с материалов официальных сайтов"):
# GRO 12V-35: table "5.000", key points "bis zu 35.000 min-1" (de/pl pages); GDS 18 E: live page "800", archive ua/uk page "800 - 1.900"
VALOVR = {('872593', 'Скорость вращения, об/мин'): ('5000 - 35000', '5000 - 35000'), ('872594', 'Скорость вращения, об/мин'): ('5000 - 35000', '5000 - 35000'),
          ('872706', 'Скорость вращения, об/мин'): ('800 - 1900', '800 - 1900')}
TF = [l.rstrip('\n').split('\t') for l in open(H + '/text_fix.tsv') if not l.startswith('#') and l.strip()]
KO = json.load(open(W + '/keep_old.json'))   # facts of our old spec lists that the Bosch tables do not give (keep_old.py)
def merge(a, b):
    have = {(r[0], r[1]) for r in a}; return a + [r for r in b if (r[0], r[1]) not in have]
rows = {p: merge(([] if p in NOMAKER else A.get(p, [])) or NONE.get(p, []), KO.get(p, [])) for p in F}
# one RU name = one UK name and back (the most used pair wins); a few pairs set by hand
PAIRFIX = {('Для', 'До'): ('Совместимость', 'Сумісність'), ('Для', 'Для'): ('Совместимость', 'Сумісність'),
           ('Диаметр отверстия в бетоне при сверлении полыми сверлильными коронками', 'Діаметр отвори в бетоні при свердлінні порожнистими свердлильними коронками'): ('Диаметр сверления в бетоне коронкой', 'Діаметр свердління в бетоні коронкою'),
           ('Точность измерения (типичная)', 'Точність вимірювання (типова)'): ('Точность измерения угла, типичная', 'Точність вимірювання кута, типова'),
           ('Макс. разрежение (турбина)', 'Макс. тиск продування (турбіна)'): ('Макс. разрежение (турбина)', 'Макс. розрідження (турбіна)')}
VALFIX = {'Bosch Line і комбіновані лазери з різьбою триноги 1/4"': 'Лінійні та комбіновані лазери Bosch з різьбою штатива 1/4"'}
for p in rows:
    rows[p] = [list(PAIRFIX.get((r[0], r[1]), (r[0], r[1]))) + [r[2], VALFIX.get(r[3], r[3])] for r in rows[p]]
pc = collections.Counter((r[0], r[1]) for v in rows.values() for r in v)
best_uk = {}; best_ru = {}
for (ru, uk), n in pc.most_common():
    best_uk.setdefault(ru, uk)
for (ru, uk), n in pc.most_common():
    best_ru.setdefault(best_uk[ru], ru)
for p in rows:
    seen = set(); out = []
    for r in rows[p]:
        uk = best_uk[r[0]]; ru = best_ru[uk]
        if (ru, uk) in seen: continue
        seen.add((ru, uk)); out.append([ru, uk, r[2], r[3]])
    rows[p] = out
def per_min(name):
    n = name.lower(); return ('ход/мин', 'ход/хв') if 'ход' in n and 'холост' not in n or 'ходов' in n else ('уд/мин', 'уд/хв') if 'удар' in n else ('кол/мин', 'кол/хв') if 'колеб' in n else ('об/мин', 'об/хв')
IMPL = [(r'^Напряжение аккумулятора', 'В', 'В'), (r'^(Макс\. )?(диаметр|Диаметр)|^Длина хода|^Макс\. глубина|^Глубина|^Макс\. ход фрезы|^Ширина строгания', 'мм', 'мм')]
def unitfix(r):
    ru, uk, a, b = r[:4]
    if a is None or b is None: return [ru, uk, a, b]
    u = per_min(ru)
    b = re.sub(r'(?<![А-Яа-яІіЇїЄєҐґ])(об|уд|ход|кол)/мин\b', r'\1/хв', b); b = re.sub(r'(?<=\d) мин\b\.?', ' хв', b); b = re.sub(r'(?<=\d) ч\b\.?', ' год', b); b = re.sub(r'(?<=\d) А·ч\b', ' А·год', b)
    a = re.sub(r'\s*(мин-1|мин\.-1|1/мин|Об/мин|об\./мин|об/мин\.)', ' ' + u[0], a); b = re.sub(r'\s*(хв-1|хв\.-1|1/хв|Об/хв|об\./хв|об/хв\.|мин-1)', ' ' + u[1], b)
    a = re.sub(r'\s*(?<![а-я])об/мин', ' ' + u[0], a) if u[0] != 'об/мин' and 'Обороты' not in ru and 'вращени' not in ru else a
    if not re.search(r', [^,]+$', ru):
        for pat, x, y in IMPL:
            if re.search(pat, ru) and re.fullmatch(r'[\d,.\s\-/]+', a) and re.fullmatch(r'[\d,.\s\-/]+', b): a, b = a.strip() + ' ' + x, b.strip() + ' ' + y; break
    return [ru, uk, re.sub(r'\s+', ' ', a).strip(), re.sub(r'\s+', ' ', b).strip()]
rows = {p: [unitfix(r) for r in v] for p, v in rows.items()}
cnt = collections.Counter((r[0], r[1]) for v in rows.values() for r in v)
C = {}; st = collections.Counter()
for pid, f in F.items():
    g = PID2G[pid]; t = T[g]; kr, ku = kit(pid, f)
    st['no kit' if not kr else 'kit'] += 1
    at = [r + ['ext'] if cnt[(r[0], r[1])] < 3 else r for r in rows[pid] if r[2] and r[3]]
    ph = PH.get(pid, {'main': '', 'extra': []})
    at = [r[:2] + list(VALOVR[(pid, r[0])]) + r[4:] if (pid, r[0]) in VALOVR else r for r in at]
    dele = [r[:2] for r in at if (pid, r[0]) in DROP]; at = [r for r in at if (pid, r[0]) not in DROP]
    C[pid] = {'desc': {'2': desc(t[1], t[2], t[3], t[4], kr, '2'), '3': desc(t[5], t[6], t[7], t[8], ku, '3')}, 'attrs': at, 'del': dele, 'main': ph['main'], 'extra': ph['extra']}
    for fp, fl, a, b in TF:
        if fp == pid:
            if a not in C[pid]['desc'][fl]: raise SystemExit('text_fix: %s %s not found' % (pid, a))
            C[pid]['desc'][fl] = C[pid]['desc'][fl].replace(a, b)
    st['attrs'] += len(at); st['ext'] += sum(1 for r in at if len(r) > 4); st['cards with photos'] += bool(ph['main'] or ph['extra'])
open(W + '/kit_miss.txt', 'w').write('\n'.join(sorted(MISS)) + '\n')
akey = lambda x: re.sub(r"[\s,.:;'\"`()/-]+", '', html.unescape(x).lower())
for pid, c in C.items():   # the writer compares names without spaces and punctuation: two rows may not fall together
    k = collections.Counter(akey(r[0]) for r in c['attrs'])
    if any(n > 1 for n in k.values()): print('NAME CLASH', pid, [x for x, n in k.items() if n > 1])
json.dump(C, open(W + '/content.json', 'w'), ensure_ascii=False, indent=0)
print(len(C), 'cards', dict(st), len(MISS), 'kit items without translation')
