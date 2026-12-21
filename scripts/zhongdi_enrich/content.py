#!/usr/bin/env python3
"""content.py <work dir>: answers of the single LLM run (gen/tr_raw_*.txt) + hand corrections (fix.tsv) + photos_final.json -> content.json for zhongdi_enrich.php
and report.txt: numbers that no source holds, RU/UK differences, wrong letters, foreign models, old attributes that would be lost (they are kept).
fix.tsv: pid (or *), field (R1 R2 U1 U2 or the RU attribute name), language (ru uk or -), old, new. Old "=" sets the whole value, new "-" removes the attribute."""
import collections, glob, html, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); F = json.load(open(W + '/facts.json')); C = json.load(open(W + '/cards_ls_0.json'))
tsv = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip() and l[0] != '#'] if os.path.exists(f) else []
un = lambda s: html.unescape(html.unescape(s)).strip(); num = lambda s: [x.replace(',', '.').rstrip('0').rstrip('.') if '.' in x.replace(',', '.') else x for x in re.findall(r'\d+(?:[.,]\d+)?', s)]
UK = {c[1]: c[2] for c in tsv(H + '/dict.tsv')}; UK.update({'Вид': 'Вид', 'Тип': 'Тип', 'Цветовая температура, К': 'Колірна температура, К'})
for c in C.values():
    n = {a[0]: {} for a in c['attrs']}
    for i, l, nm, t in c['attrs']: n[i][l] = nm
    for v in n.values():
        if '2' in v and '3' in v: UK.setdefault(v['2'], v['3'])
AL = collections.defaultdict(list); [AL[c[0]].append(c[1]) for c in tsv(H + '/alias.tsv')]
FIX = collections.defaultdict(list); [FIX[c[0]].append(c[1:]) for c in tsv(H + '/fix.tsv')]
G = {}; rep = []; st = collections.Counter()
for f in sorted(glob.glob(W + '/gen/tr_raw_*.txt')):
    cur = None
    for l in open(f, encoding='utf-8'):
        l = l.rstrip('\n').strip()
        if l.startswith('```') or not l: continue
        m = re.match(r'@@\s*(\d+)', l)
        if m: cur = m[1]; G[cur] = dict(a=[], t={}); continue
        p = [x.strip() for x in l.split(' | ')]
        if cur is None: rep.append('BAD %s %s' % (f, l[:80])); continue
        if p[0] == 'A' and len(p) == 4: G[cur]['a'].append(p[1:])
        elif p[0] in ('R1', 'R2', 'U1', 'U2') and len(p) >= 2: G[cur]['t'][p[0]] = ' | '.join(p[1:])
        else: rep.append('BAD LINE %s %s: %s' % (f[-7:-4], cur, l[:120]))
def norm(s):
    for a, b in (('\u2013', '-'), ('\u2014', '-'), ('\u00ab', '"'), ('\u00bb', '"'), ('\u201c', '"'), ('\u201d', '"'), ('\u2019', "'"), ('\u02bc', "'"), ('\u2103', '\u00b0C'), ('\u00d7', 'x'), ('\u00a0', ' '), ('\u0451', '\u0435'), ('\u2126', '\u03a9')): s = s.replace(a, b)
    return re.sub(r'(\d) ?\u00b0 ?[C\u0421]\b', '\\1 \u00b0C', re.sub(r'(?<=\d)\s?[\u0445\u0425](?![\u0430-\u044f\u0456\u0457\u0454])', 'x', re.sub(r'\s+', ' ', s))).strip(' ;')
O = {}
for p, g in G.items():
    if p not in C: rep.append('UNKNOWN ID ' + p); continue
    x = F[p]; src = ' '.join([x['name'], x['name_uk'], x.get('maker', ''), x['old'], x['old_uk'], json.dumps([x.get(k) for k in ('spare', 'arch', 'wst', 'tcom', 'rcs', 'dist', 'db')], ensure_ascii=False)]).replace('\\', ' ')
    N = set(num(src)) | {str(int(float(n) * k)) for n in num(src) for k in (10, 100, 1000) if '.' in n or k > 1 and len(n) < 4 and float(n) * k % 1 == 0} | {n.lstrip('0') for n in num(src)}
    GONE = set(); at = {}; T = {k: norm(v) for k, v in g['t'].items()}
    for n, r, u in g['a']:
        n = n.strip()
        if n not in UK: rep.append('NAME %s %s = %s' % (p, n, r)); continue
        r, u = norm(r), norm(u)
        if not r or r.lower() in ('-', 'нет данных') or u in ('', '-'): continue
        if n in at: rep.append('TWICE %s %s: %s / %s' % (p, n, at[n][0], r)); continue
        at[n] = [r, u]
    for q in ('*', p):
        for c in FIX[q]:
            fld, lg, a, b = c[0], c[1], c[2], c[3] if len(c) > 3 else ''
            if fld in ('R1', 'R2', 'U1', 'U2'):
                if a == '=': T[fld] = b; st['by hand'] += 1
                elif a in T.get(fld, ''): T[fld] = re.sub(r'\s+', ' ', T[fld].replace(a, b)).strip(); st['fix'] += 1
                elif q != '*': rep.append('FIX NOT FOUND %s %s %s' % (p, fld, a[:60]))
            elif b == '-' and a == '=': at.pop(fld, None); GONE.add(fld)
            elif a == '=': r, _, u = b.partition(' | '); at[fld] = [r, u or r]
            elif fld in at or fld == '*':
                for k in ([fld] if fld != '*' else list(at)):
                    for i in (0, 1):
                        if lg in ('-', ('ru', 'uk')[i]): at[k][i] = at[k][i].replace(a, b)
            elif q != '*': rep.append('FIX NOT FOUND %s %s' % (p, fld))
    db = {}
    for i, l, n, t in C[p]['attrs']: db.setdefault(i, {})[l] = (n, un(t))
    # wording rules found while reading the cards
    code = re.search(r'\b(?:[BCDGN]\d{1,2}-\d+|79-\d{4}|409-\d+)\b', x['name'].replace('С', 'C').replace('В', 'B'))
    if 'Форма жала' in at and re.search(r'^[A-Z]\d+-\d+', at['Форма жала'][0]): at.setdefault('Тип', at['Форма жала']); at.pop('Форма жала')
    if code and at.get('Тип', [''])[0] in ('жало для паяльника', 'жало', 'сменное жало'): at['Тип'] = [code[0], code[0]]
    if 'Дополнительная линза' in at: at['Дополнительная линза'] = [v[:1].upper() + v[1:] for v in at['Дополнительная линза']]
    if 'Дополнительные характеристики' in at:
        q = [[y for y in v.split('; ') if not re.match(r'форма(?: л[іи]нз.)?: (?:круг|квадрат|прямоуг|прямокут)', y)] for v in at['Дополнительные характеристики']]
        if len(q[0]) != len(q[1]): rep.append('PARTS %s Дополнительные характеристики' % p)
        at['Дополнительные характеристики'] = ['; '.join(v) for v in q]
        if not q[0]: at.pop('Дополнительные характеристики')
    if 'Диаметр, мм' in at and 'Ширина ленты, мм' in at and at['Диаметр, мм'][0] == at['Ширина ленты, мм'][0]: at.pop('Диаметр, мм')
    for v in at.values():
        for i in (0, 1): v[i] = re.sub(r'(\d),0x', r'\1x', v[i])
        v[1] = v[1].replace('обтяжен', 'обважнен').replace('Обтяжен', 'Обважнен')
    for k in ('U1', 'U2'): T[k] = T.get(k, '').replace('обтяжен', 'обважнен').replace('Обтяжен', 'Обважнен')
    for k in ('R1', 'R2', 'U1', 'U2'): T[k] = re.sub(r'(\d),0x', r'\1x', T.get(k, ''))
    if re.match('(?:Вакуумный |Поршневой )?[Оо]ловоотсос', x['name']) and 'Сменные жала' in at:
        r, u = at.pop('Сменные жала'); d = at.setdefault('Дополнительные характеристики', ['', '']); d[0] = '; '.join(filter(None, [d[0], 'сменное сопло: ' + r])); d[1] = '; '.join(filter(None, [d[1], 'змінне сопло: ' + u]))
    if at.get('Тип крепления', [''])[0] == 'налобное': at['Тип крепления'] = ['налобная', 'налобна']
    SV = [(r'([Аа])втономна підсвітка', r'\1втономне підсвічування'), (r'([Вв])будованою (LED-|світлодіодною )підсвіткою', lambda m: m[1] + 'будованим ' + {'LED-': 'LED-', 'світлодіодною ': 'світлодіодним '}[m[2]] + 'підсвічуванням'), (r'([Сс])вітлодіодна підсвітка', r'\1вітлодіодне підсвічування'), (r'([Вв])будована світлодіодне', r'\1будоване світлодіодне'), (r'([Вв])будована підсвітка', r'\1будоване підсвічування'), (r'\bпідсвітка\b', 'підсвічування'), (r'\bПідсвітка\b', 'Підсвічування'), (r'підсвітки', 'підсвічування'), (r'підсвітку', 'підсвічування'), (r'підсвіткою', 'підсвічуванням'),
          (r'([Рр])іжуч', r'\1ізальн'), (r'(середнього|великого|малого|різного|збільшеного) перетину', r'\1 перерізу'), (r'\(зарядка через USB', '(заряджання через USB'), (r'USB-зарядкою', 'USB-заряджанням'), (r'при натисканні курка', 'після натискання курка'), (r'([Мм])іні-паяльник', r'\1ініпаяльник'), (r'термоусадков(их|і|а|у|ою|ими)\b', r'термоусаджувальн\1'), (r'термозбіжн', 'термоусаджувальн'), (r'(майстр\w+) по роботі з (пластиком|металом)', r'\1, які працюють із \2'), (r'при розігріві', 'під час розігріву'), (r'при демонтажі', 'під час демонтажу'), (r'методом протяжки', 'методом протягування'), (r'комплектуючих', 'компонентів'), (r'([Мм])іні-дриль', r'\1інідриль'), (r'([Мм])іні-праска', r'\1ініпраска'), (r'точної пайки', 'точного паяння'), (r'тривалої пайки', 'тривалого паяння'), (r'\bпайкою\b', 'паянням'), (r'\bпайк[аиу]\b', 'паяння'), (r'в зоні хвата\b', 'в зоні хвату'),
          (r'(роз\'єм|порт) зарядки', r'\1 заряджання'), (r'[Мм]іні-випалювач', lambda m: m[0][0] + 'інівипалювач')]
    for a, b in SV:
        for k in ('U1', 'U2'): T[k] = re.sub(a, b, T.get(k, ''))
        for v in at.values(): v[1] = re.sub(a, b, v[1])
    dele = []; now = {d['2'][0]: (d['2'][1], d['3'][1]) for d in db.values() if '2' in d and '3' in d}
    if 'Вид' in at and 'Вид' in now: at['Вид'] = [now['Вид'][0], now['Вид'][1].replace('пістолет, що клеїть', 'клейовий пістолет')]  # one wording for the whole shop
    n = 'Тип нагревательного элемента'
    if n in at:
        r, u = at[n]; o = now.get(n, ('', ''))[0].lower()
        if re.search('слюд', r, re.I): r, u = 'Нихромовый, на слюдяной основе', 'Ніхромовий, на слюдяній основі'
        if o and not ('нихром' in o and 'нихром' in r.lower() or 'керам' in o and 'керам' in r.lower()): rep.append('HEATER %s %s: %s -> %s' % (p, x['name'][:40], o, r))
        at[n] = [r[:1].upper() + r[1:], u[:1].upper() + u[1:]]
    # one spelling of the same value over the brand
    for n in ('Материал жала', 'Особенности', 'Цвет', 'Материал рукоятки', 'Материал корпуса', 'Тип вилки', 'Форма жала', 'Тип', 'Материал', 'Назначение', 'Комплектация', 'Вид', 'Питание', 'Дополнительные характеристики'):
        if n in at and not (n == 'Вид' and at[n][0].lower() in ('контактные', 'импульсные')): at[n] = [v[:1].lower() + v[1:] if re.match('[А-ЯІЇЄҐ][а-яіїєґ\']+', v) else v for v in at[n]]
    if at.get('Вид', [''])[0] in ('контактные', 'импульсные'): at['Вид'] = [v[:1].upper() + v[1:] for v in at['Вид']]
    for n in ('Ширина ленты, мм', 'Длина кабеля, м', 'Диаметр, мм', 'Длина, мм'):
        if n in at: at[n] = [re.sub(r'^(\d+),0$', r'\1', v) for v in at[n]]
    if at.get('Тип нагревательного элемента', [''])[0].startswith('PTC'): at['Тип нагревательного элемента'] = ['Керамический (PTC)', 'Керамічний (PTC)']
    if 'Сертификация' in at: at['Сертификация'] = [v.replace('TUV, GS', 'TÜV Rheinland, GS').replace('Rheinland GS', 'Rheinland, GS') for v in at['Сертификация']]
    if 'Подсветка' in at: at['Подсветка'] = [v[:1].upper() + v[1:] for v in at['Подсветка']]
    for i, d in db.items():
        if '2' not in d or '3' not in d: continue
        n = d['2'][0]
        if n in at: continue
        if n in GONE: dele.append([n, d['3'][0]]); continue
        if any(a in at for a in AL.get(n, [])): dele.append([n, d['3'][0]]); st['replaced'] += 1; continue
        at[n] = [d['2'][1], d['3'][1]]; st['old kept'] += 1; n.startswith('Страна') or rep.append('OLD KEPT %s %s = %s' % (p, n, d['2'][1][:90]))
    for n, (r, u) in at.items():
        if set(num(r)) != set(num(u)): rep.append('NUM RU/UK %s %s: %s / %s' % (p, n, r, u))
        bad = [v for v in num(r) if v not in N]
        if bad: rep.append('NUM %s %s: %s -> %s' % (p, n, r[:140], bad))
        if re.search('[\u0456\u0457\u0454\u0491]', r): rep.append('UK IN RU %s %s: %s' % (p, n, r[:80]))
        if re.search('[\u044b\u044d\u044a]', u): rep.append('RU IN UK %s %s: %s' % (p, n, u[:80]))
        if n.endswith(', Вт') and re.search('Вт', r) or n.endswith(', В') and re.search(r'\bВ\b', r) or n.endswith(', мм') and 'мм' in r or n.endswith(', г') and re.search(r'\bг\b', r): rep.append('UNIT %s %s: %s' % (p, n, r))
        if re.search('[<>&]', r + u): rep.append('SIGN %s %s: %s' % (p, n, r[:60]))
    if len(T) != 4: rep.append('NO TEXT %s %s' % (p, sorted(T))); continue
    own = set(re.findall(r'(?:ZD|DZ|TLW|WD|MG|CH|FS)-? ?\d+\w*(?:-\w+)*', x['name'].upper()))
    for a, b in (('R', 'U'),):
        r, u = T['R1'] + ' ' + T['R2'], T['U1'] + ' ' + T['U2']
        if set(num(r)) != set(num(u)): rep.append('TEXT NUM RU/UK %s: %s / %s' % (p, num(r), num(u)))
        bad = [v for v in num(r + ' ' + u) if v not in N]
        if bad: rep.append('TEXT NUM %s: %s | %s' % (p, sorted(set(bad)), r[:120]))
        if re.search('[\u0456\u0457\u0454\u0491]', r): rep.append('UK IN RU TEXT ' + p)
        if re.search('[\u044b\u044d\u0451\u044a]', u): rep.append('RU IN UK TEXT %s %s' % (p, re.findall(r'\S*[\u044b\u044d\u0451\u044a]\S*', u)))
        for w in re.findall(r'(?i)незаменим\w*|идеальн\w*|отличн\w+ выбор\w*|высочайш\w*|наилучш\w*|широк\w+ спектр\w*|являєт\w*|являют\w*|повинн?[аоні]\b|на протязі|при робот\w*|наступн\w+|незамінн\w*|ідеальн\w*|найкращ\w*|широк\w+ спектр\w*|гаранти\w*|гаранті\w*|наявн\w*|купит\w*|купув\w*|жал[аоу] паяльн\w+ ванн\w*|скидк\w*|знижк\w*|приймач|отвертк\w*(?=.*вікрут)', r + ' ' + u): rep.append('WORD %s: %s' % (p, w))
        if re.search('[<>&]', r + u): rep.append('SIGN IN TEXT ' + p)
        for m in set(re.findall(r'(?:ZD|DZ|TLW|WD)-? ?\d+\w*(?:-\w+)*', (r + ' ' + u).upper())):
            if m.replace('-', '').replace(' ', '') not in re.sub(r'[- ]', '', x['name'].upper()): rep.append('MODEL %s: %s in the text of %s' % (p, m, x['name'][:50]))
        if len(r) < 260 or len(u) < 260: rep.append('SHORT %s %d %d' % (p, len(r), len(u)))
        if len(r) > 1300: rep.append('LONG %s %d' % (p, len(r)))
    esc = lambda s: s.replace('<', '&lt;').replace('>', '&gt;')
    O[p] = dict(desc={'2': '<p>%s</p>\n<p>%s</p>' % (T['R1'], T['R2']), '3': '<p>%s</p>\n<p>%s</p>' % (T['U1'], T['U2'])}, attrs=[[n, UK[n], v[0], v[1]] for n, v in at.items()], main='', extra=[]); O[p]['del'] = dele
    st['cards'] += 1; st['attrs'] += len(at)
f = W + '/photos_final.json'
if os.path.exists(f):
    for p, u in json.load(open(f)).items():
        if p in O: O[p]['main'], O[p]['extra'] = u['main'], u['extra']
for x in tsv(H + '/keep_pics.tsv'):
    if x[0] in O:
        for l in ('2', '3'): O[x[0]]['desc'][l] += '\n' + x[1]
sys.path.insert(0, H + '/../lib'); import kit_purpose; kit_purpose.finish(O, C)   # kit and purpose go to the text, never to the attributes (Vadym 2026-12-21)
json.dump(O, open(W + '/content.json', 'w'), ensure_ascii=False); open(W + '/report.txt', 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print(dict(st), 'missing', len(set(C) - set(O)), dict(collections.Counter(re.match(r'[A-Z/ ]+', r)[0].strip() for r in rep)))
