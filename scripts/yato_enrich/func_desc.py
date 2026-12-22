#!/usr/bin/env python3
"""The attribute "Функции" of a TOYA card goes to the description, never stays an attribute (Vadym 2026-12-22):
  <h2>Дополнительные функции</h2><ul><li>...</li></ul>  (UK "Додаткові функції")
put before the blocks "Назначение" / "Комплектация" (kit_purpose.py), at the end of the text when there are none.

items(ru, uk)  -> ([RU items], [UK items]) or None when the two languages do not pair: the value split at top-level commas and
                  semicolons; func_fix.tsv rewrites terse toya24.pl items ("стоп", "прицепы"); "COB 100%, COB 50%" and the spray
                  patterns of watering guns ("полив, конус, туман") are joined into one item; repeats dropped.
add(text, lang, items) -> text with the block; a text that has the heading already is returned as it is.
finish(C, A)   -> content.json of content.py in place: rows "Функции" leave c['attrs'] and become the block of c['desc'].
Texts here are plain HTML (decoded). Self-test: python3 func_desc.py
"""
import html, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import kit_purpose as KP

NAME = ('Функции', 'Функції')
HEAD = {'2': 'Дополнительные функции', '3': 'Додаткові функції'}
SPRAY = {'2': ('Режимы струи', {'поток', 'полив', 'конус', 'туман', 'душ', 'full', 'вертикальный', 'центральный поток', 'круглый', 'струя', 'центральная'}),
         '3': ('Режими струменя', {'потік', 'полив', 'конус', 'туман', 'душ', 'full', 'вертикальний', 'центральний потік', 'круглий', 'струмінь', 'центральна'})}
COB = {'2': 'Режимы COB', '3': 'Режими COB'}


def _fixes():
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'func_fix.tsv'); I, V = {}, {}
    for l in open(f, encoding='utf-8'):
        if l[0] == '#' or not l.strip(): continue
        k, r, u, rn, un = l.rstrip('\n').split('\t')
        if k == 'v': V[r.lower(), u.lower()] = (rn.split(' ; '), un.split(' ; '))
        else: I[r.lower(), u.lower()] = (rn, un)
    return I, V


FIX_I, FIX_V = _fixes()


def is_func(name_ru): return KP.clean(name_ru) == NAME[0]


def _split(s):
    out = []
    for x in KP._top(s, ';'): out += KP._top(x, ',')
    m = []
    for x in out:                                         # "нож, напр. для ремней" is one item
        if m and re.match(r'напр\.', x, re.I): m[-1] += ', ' + x
        else: m.append(x)
    return m


def _fix_item(r, u):
    for (a, b), (an, bn) in FIX_I.items():
        if a[0] == '^' and r.lower().startswith(a[1:]) and u.lower().startswith(b[1:]): return an + r[len(a) - 1:], bn + u[len(b) - 1:]
        if (r.lower(), u.lower()) == (a, b): return an, bn
    return r, u


def _join(items, lang):
    """COB levels and spray patterns into one item each, at the place of the first one"""
    out, cob, spr = [], [], []; name, words = SPRAY[lang]
    n_spr = sum(x.lower() in words for x in items)
    for x in items:
        if re.fullmatch(r'COB \d+%', x): cob.append(x[4:]); x = '\0cob' if len(cob) == 1 else None
        elif n_spr > 1 and x.lower() in words:
            if x.lower() not in [s.lower() for s in spr]: spr.append(x)
            x = '\0spr' if len(spr) == 1 and x == spr[0] else None
        if x: out.append(x)
    return [COB[lang] + ': ' + ', '.join(cob) if x == '\0cob' else name + ': ' + ', '.join(spr) if x == '\0spr' else x for x in out]


def items(ru, uk):
    r, u = KP.clean(ru), KP.clean(uk)
    if (r.lower(), u.lower()) in FIX_V: a, b = FIX_V[r.lower(), u.lower()]
    else:
        a, b = _split(r), _split(u)
        if len(a) != len(b): return None
        a, b = map(list, zip(*[_fix_item(x, y) for x, y in zip(a, b)])) if a else ([], [])
        a, b = _join(a, '2'), _join(b, '3')
    up = lambda x: x[:1].upper() + x[1:]; out = []
    for z in (a, b):
        seen, o = set(), []
        for x in z:
            x = up(x.strip(' .;,'))
            if x and x.lower() not in seen: seen.add(x.lower()); o.append(x)
        out.append(o)
    return out if out[0] and len(out[0]) == len(out[1]) else None


def has_block(text, lang): return bool(re.search(r'<h[1-6][^>]*>\s*%s\s*</h' % HEAD[lang], text, re.I))


def add(text, lang, its):
    t = text.rstrip()
    if not its or has_block(t, lang): return t
    h = re.findall(r'<(h[23])\b', t); h = h[-1] if h else 'h2'
    b = '<%s>%s</%s>\n<ul>\n%s\n</ul>' % (h, HEAD[lang], h, '\n'.join('<li>%s</li>' % html.escape(x, quote=False) for x in its))
    w = r'(?:Назначение|Комплектация)' if lang == '2' else r'(?:Призначення|Комплектація)'
    m = re.search(r'<h[1-6][^>]*>\s*%s\s*</h[1-6]>' % w, t)
    return t[:m.start()] + b + '\n' + t[m.start():] if m else t + '\n' + b


def plain(stored):
    """stored text -> plain HTML: tags decoded, and the entities of the old text too (&nbsp; &oslash; &quot;), so that the writer's
    read-back (html_entity_decode of the stored text) equals what was sent; &lt; &gt; &amp; stay (they are text, not markup)"""
    return re.sub(r'&(?!(?:lt|gt|amp);)#?\w+;', lambda m: html.unescape(m.group(0)), html.unescape(stored))


def finish(C, A):
    """C: pid -> {desc, attrs: [[RU name, UK name, ru, uk(, ext)]], ...}; A: dump with desc (as stored). Returns pids left for an eye."""
    n, bad = 0, []
    for p, c in C.items():
        f = [a for a in c['attrs'] if is_func(a[0])]
        if not f: continue
        its = items(f[0][2], f[0][3])
        if not its: bad.append(p); continue
        c['attrs'] = [a for a in c['attrs'] if not is_func(a[0])]; c.setdefault('del', []).append(list(NAME))
        d = c['desc'] or {l: plain(A[p]['desc'][l]) for l in '23'}
        c['desc'] = {l: add(d[l], l, its[i]) for i, l in enumerate('23')}; n += 1
    print('functions written to the text of', n, 'cards; not paired', len(bad), bad[:20])
    return bad


if __name__ == '__main__':
    assert items('резка проводов, съемник изоляции', 'різання проводів, знімач ізоляції') == [['Резка проводов', 'Съемник изоляции'], ['Різання проводів', 'Знімач ізоляції']]
    assert items('стоп', 'стоп') == [['Перекрытие подачи воды (функция STOP)'], ['Перекриття подачі води (функція STOP)']]
    assert items('как повербанк 4400 мАч', 'як повербанк 4400 мАг') == [['Работа как повербанк 4400 мАч'], ['Робота як повербанк 4400 мАг']]
    assert items('поток, полив, конус, туман, душ, конус, FULL', 'потік, полив, конус, туман, душ, конус, FULL')[0] == ['Режимы струи: поток, полив, конус, туман, душ, FULL']
    assert items('поток, туман, регулировка расхода', 'потік, туман, регулювання витрати') == [['Режимы струи: поток, туман', 'Регулировка расхода воды'], ['Режими струменя: потік, туман', 'Регулювання витрати води']]
    assert items('COB 100%, COB 50%, красный свет', 'COB 100%, COB 50%, червоне світло')[1] == ['Режими COB: 100%, 50%', 'Червоне світло']
    assert items('REL; MAX/MIN; запись данных', 'REL; MAX/MIN; запис даних')[0] == ['REL', 'MAX/MIN', 'Запись данных']
    assert items('фонарик, нож, напр. для ремней, свисток', 'ліхтарик, ніж, напр. для ременів, свисток')[0] == ['Фонарик', 'Нож, напр. для ремней', 'Свисток']
    t = '<p>A</p>\n<h2>Назначение</h2>\n<p>B</p>'; x = add(t, '2', ['Резка'])
    assert x == '<p>A</p>\n<h2>Дополнительные функции</h2>\n<ul>\n<li>Резка</li>\n</ul>\n<h2>Назначение</h2>\n<p>B</p>' and add(x, '2', ['Резка']) == x
    assert plain('&lt;p&gt;a&amp;nbsp;b &amp;quot;c&amp;quot; &amp;lt;d&lt;/p&gt;') == '<p>a\xa0b "c" &lt;d</p>'
    assert add('<p>A</p>', '3', ['Різання']).endswith('<h2>Додаткові функції</h2>\n<ul>\n<li>Різання</li>\n</ul>')
    print('ok')
