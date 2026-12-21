#!/usr/bin/env python3
"""Kit and purpose of a product card live in the description, never in the attributes (Vadym 2026-12-21).

  purpose -> <h2>Назначение</h2><p>...</p>, kit -> <h2>Комплектация</h2><ul><li>...</li></ul>, both at the end of the text, in this order.

An enrichment script calls split_attrs() on its final attribute rows and add_blocks() on each text:
    attrs, kit, use = split_attrs(attrs)            # attrs = [[RU name, UK name, RU value, UK value], ...]
    desc['2'] = add_blocks(desc['2'], '2', use_text(use[0], '2', name_ru), kit_items(kit[0]) if kit else [])
Shortcut for a whole content.json: finish(O, cards) right before the dump. Known purposes read "Подходит для ..." (use_phrases.tsv);
a value without a phrase is written as it is, as a sentence of its own. Nothing stops the run.
Texts here are plain HTML (decoded); encoding for the database stays with the caller. Self-test: python3 kit_purpose.py
"""
import html, json, os, re

KIT = {'комплектация', 'комплект поставки', 'в комплекте', 'комплект', 'состав набора', 'содержимое набора'}
USE = {'назначение', 'применение', 'область применения', 'основное применение'}
HEAD = {'2': ('Назначение', 'Комплектация'), '3': ('Призначення', 'Комплектація')}
UNIT = r'(?:мм|см|м|г|кг|л|мл|в|вт|квт|а|мач|ач|гц|кгц|дюйм\w*|"|°c?|бар|нм|дж)\b'


def clean(s):
    s = html.unescape(html.unescape(s or '')).replace('\u200b', '').replace('\xa0', ' ').replace('\u2013', '-').replace('\u2014', '-')
    return re.sub(r'\s+', ' ', s).strip(' ;,')


def is_kit(name_ru): return clean(name_ru).lower().rstrip(':') in KIT
def is_use(name_ru): return clean(name_ru).lower().rstrip(':') in USE


def split_attrs(attrs):
    """[[RU name, UK name, ru, uk], ...] -> (rows without kit and purpose, (ru, uk) kit or None, (ru, uk) purpose or None)"""
    rest, kit, use = [], None, None
    for a in attrs:
        if is_kit(a[0]): kit = kit or (a[2], a[3])
        elif is_use(a[0]): use = use or (a[2], a[3])
        else: rest.append(a)
    return rest, kit, use


def _top(s, sep):
    """split at separators outside brackets"""
    out, cur, d = [], '', 0
    for i, c in enumerate(s):
        if c == '(': d += 1
        elif c == ')': d = max(0, d - 1)
        if d == 0 and s.startswith(sep, i) and (sep == ';' or re.match(r',\s', s[i:i + 2])): out.append(cur); cur = ''; continue
        cur += c
    return [x.strip() for x in out + [cur] if x.strip()]


def _is_size(x):
    """a fragment that continues the previous item: "11", "2,5 мм", "H2", "T10", "#0 x 60" """
    if re.match(r'^(?:[#ØøO\u2205]\s?)?\d', x): return not re.match(r'^\d+ (?!%s)[а-яёіїєґ]{4,}' % UNIT, x, re.I)
    return bool(re.match(r'^(?:[A-Z]{1,3}\d[\w.,/-]*)(?:\s|$|x|\()', x)) and not re.search(r'[а-яёіїєґ]{4,}', x)


def _count(x):
    x = re.sub(r'(^|[(;,] ?)[xх\u00d7](\d+): ?', lambda m: '%sпо %s шт.: ' % (m[1], m[2]), x)                        # "(x20: M12, M14; x10: M6)"
    x = re.sub(r' [xх\u00d7] ?(\d+) ?шт\b\.?', r' - \1 шт.', x)
    x = re.sub(r'\s*-\s*(\d+)\s*(шт|пар\w*|компл\w*)\b\.?', lambda m: ' - %s %s' % (m[1], 'шт.' if m[2] == 'шт' else m[2]), x)
    x = re.sub(r'(?<=(?:мм|см|кг|мл|ач|ом)) [xх\u00d7](\d+)(?=$|[\s,;)])', r' - \1 шт.', x, flags=re.I)             # "4x64 мм x30"
    x = re.sub(r'(?<=[^\s\dxх\u00d7]) [xх\u00d7] ?(\d+)(?=$|[\s,;)])(?! ?(?:мм|см|м|г)\b)', r' - \1 шт.', x)      # "сверла x3"
    x = re.sub(r'(\d) x(\d+)(?=$|[,;)])', r'\1 - \2 шт.', x)                                                      # "81108 x2"
    x = re.sub(r'\((\d+) ?шт\)', r'(\1 шт.)', x); x = re.sub(r' \((\d+) шт\.\)$', r' - \1 шт.', x)
    return re.sub(r'шт\.\.', 'шт.', x)


def kit_items(value):
    s = clean(value); parts = _top(s, ';')
    if len(parts) == 1:
        parts = []
        for x in _top(s, ','):
            if parts and (_is_size(x) or re.search(r'(?:и т\. ?[пд]\.?|и др\.?|тощо|та ін\.?)(?: [xх]\d+)?$', x)): parts[-1] += ', ' + x
            else: parts.append(x)
    else:
        p2 = []
        for x in parts:                                      # "57 насадок: M5, M6; S0-S3; PZ0, PZ1" is one item
            if p2 and _is_size(x) and not re.search(r'\d ?шт', x) and not re.search(r'[а-яёіїєґ]{3}', x.split('(')[0], re.I): p2[-1] += '; ' + x
            else: p2.append(x)
        parts = p2
    out = []
    for x in parts:
        x = _count(x).strip(' .;,-')
        if re.search(r'\bшт$', x): x += '.'
        if x: out.append(x[0].upper() + x[1:])
    return out


def is_plural(name, lang):
    """number of the first word of a product name, for "Подходит" / "Подходят" """
    w = re.match(r'["\s]*([А-Яа-яЁёІіЇїЄєҐґ\'-]+)', clean(name)); w = w[1].lower() if w else ''
    if '-' in w: f, z = w.split('-', 1); w = z if f in ('пресс', 'прес', 'мини', 'міні', 'микро', 'мікро') else f      # "мультиметр-клещи" is one device
    if w in ('мини', 'міні', 'супер'): return False
    pl_a = {'сверла', 'лезвия', 'полотна', 'кольца', 'жала', 'долота', 'зубила', 'крепления', 'сопла', 'стекла', 'ворота',
            'свердла', 'леза', 'кільця', 'вила', 'скла'}
    return w in pl_a or bool(re.search(r'(?:ы|и|ые|ие)$' if lang == '2' else r'(?:и|і|ї)$', w))


def use_text(phrase, lang, name):
    """phrase = "для ...", grammatical after "Подходит"; the result is one sentence"""
    p = clean(phrase).rstrip('.'); v = {'2': ('Подходит ', 'Подходят '), '3': ('Підходить ', 'Підходять ')}[lang][is_plural(name, lang)]
    return v + p[0].lower() + p[1:] + '.'


def has_block(text, lang, kind):
    """kind 0 purpose, 1 kit: a heading of this block is already in the text"""
    w = (r'(?:назначение|применение|область применения)', r'(?:комплектация|комплект поставки|в комплекте|в комплект входит|содержимое набора)') if lang == '2' else \
        (r'(?:призначення|застосування|сфера застосування)', r'(?:комплектація|комплект постачання|комплект поставки|у комплекті|в комплекті|до комплекту входить|вміст набору)')
    return bool(re.search(r'(?<!<li>)<(h[1-6]|strong|b|p)[^>]*>\s*(?:<(?:strong|b)>)?\s*' + w[kind] + r'[^<.]{0,60}</', text, re.I))


def add_blocks(text, lang, use='', kit=()):
    t = text.rstrip(); h = re.findall(r'<(h[23])\b', t); h = h[-1] if h else 'h2'; e = lambda s: html.escape(s, quote=False)
    if use and not has_block(t, lang, 0): t += '\n<%s>%s</%s>\n<p>%s</p>' % (h, HEAD[lang][0], h, e(use))
    if kit and not has_block(t, lang, 1): t += '\n<%s>%s</%s>\n<ul>\n%s\n</ul>' % (h, HEAD[lang][1], h, '\n'.join('<li>%s</li>' % e(x) for x in kit))
    return t


def phrases():
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'use_phrases.tsv')
    return {(c[0], c[1]): (c[2], c[3]) for c in (l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l[0] != '#')}


def phrase(P, ru, uk):
    k = (clean(ru), clean(uk))
    if k in P: return P[k]
    if all(re.match('для ', x, re.I) and not re.search('[,;]', x) for x in k): return k      # already "для ...", one item, no broken cases


def _blocks(texts, names, kit, use, P):
    f = phrase(P, *use) if use else None; out = {}; plain = lambda s: s[:1].upper() + s[1:].rstrip('.') + '.' if s else ''
    k = [kit_items(x) for x in kit] if kit else [[], []]
    for i, l in enumerate('23'): out[l] = add_blocks(texts[l], l, use_text(f[i], l, names[l]) if f else plain(clean(use[i])) if use else '', k[i])
    return out


def finish(O, cards):
    """O: pid -> {desc, attrs: [[RU name, UK name, ru, uk]], ...}; cards: dump with name and desc (as stored) by language. Changes O in place."""
    P = phrases(); n = 0
    for p, c in O.items():
        c['attrs'], kit, use = split_attrs(c['attrs'])
        if not kit and not use: continue
        d = cards[p]; c['desc'] = _blocks(c['desc'] or {l: html.unescape(d['desc'][l]) for l in '23'}, d['name'], kit, use, P); n += 1
    print('kit and purpose written to the text of', n, 'cards')


def finish_plan(plan, names):
    """the same for a unit_enrich plan: cards -> {before: {desc}, desc, ops|attrs: [{name, ru, uk}]}; names: pid -> {'2', '3'}"""
    P = phrases(); n = 0
    for p, c in (plan['cards'] or {}).items():
        key = 'ops' if 'ops' in c else 'attrs'; o = c.get(key) or []; kit = next(((x['ru'], x['uk']) for x in o if is_kit(x['name'])), None); use = next(((x['ru'], x['uk']) for x in o if is_use(x['name'])), None)
        if not kit and not use: continue
        c[key] = [x for x in o if not is_kit(x['name']) and not is_use(x['name'])]; b = c['before']['desc']
        c['desc'] = _blocks(c.get('desc') or {l: html.unescape(b[l]) for l in '23'}, names[p], kit, use, P); n += 1
    print('kit and purpose written to the text of', n, 'cards')


if __name__ == '__main__':
    T = [("горелка, шланг, сопла x3", ['Горелка', 'Шланг', 'Сопла - 3 шт.']),
         ('головки 1/2" 10, 11, 12 мм (L=38 мм), головки 1/4" 4, 4,5, 5 мм (L=25 мм)', ['Головки 1/2" 10, 11, 12 мм (L=38 мм)', 'Головки 1/4" 4, 4,5, 5 мм (L=25 мм)']),
         ("прямые шплинты x555 (1,6x25 мм x150, 4x64 мм x30)", ['Прямые шплинты - 555 шт. (1,6x25 мм - 150 шт., 4x64 мм - 30 шт.)']),
         ("Мультиметр UNI-T UT181A - 1 шт, термопара- 2 шт, щуп - 1 пара", ['Мультиметр UNI-T UT181A - 1 шт.', 'Термопара - 2 шт.', 'Щуп - 1 пара']),
         ("биты H1,5, H2, H2,5, H3; адаптер 1/2\" x 3/8\"", ['Биты H1,5, H2, H2,5, H3', 'Адаптер 1/2" x 3/8"']),
         ("термофен; подставка; 3 сменные насадки", ['Термофен', 'Подставка', '3 сменные насадки']),
         ("Угломер-1 шт., кабель Type-C-1 шт.", ['Угломер - 1 шт.', 'Кабель Type-C - 1 шт.']),
         ("наждачная бумага 3x3 см, мебельные скобы 8 мм x100", ['Наждачная бумага 3x3 см', 'Мебельные скобы 8 мм - 100 шт.']),
         ("шайбы x30 (x20: M12, M14; x10: M6)", ['Шайбы - 30 шт. (по 20 шт.: M12, M14; по 10 шт.: M6)']),
         ("отвертка; 57 насадок: M5, M6; S0-S3; #0, #1; кейс", ['Отвертка', '57 насадок: M5, M6; S0-S3; #0, #1', 'Кейс']),
         ("сменные насадки (6 шт.); кейс", ['Сменные насадки - 6 шт.', 'Кейс'])]
    for v, w in T: assert kit_items(v) == w, (kit_items(v), w)
    assert use_text('для металла', '2', 'Сверла по металлу') == 'Подходят для металла.' and use_text('для металу', '3', 'Свердло') == 'Підходить для металу.'
    assert not is_plural('Мультиметр-клещи UT200', '2') and is_plural('Клещи токовые', '2') and kit_items('насадки для мячей, матрасов и т.п. x4') == ['Насадки для мячей, матрасов и т.п. - 4 шт.']
    x = add_blocks('<p>A</p>', '2', 'Подходит для металла.', ['Ключ']); assert x == add_blocks(x, '2', 'Подходит для металла.', ['Ключ'])
    O = {'1': dict(desc={}, attrs=[['Назначение', 'Призначення', 'металл', 'метал'], ['Комплектация', 'Комплектація', 'ключ x2', 'ключ x2'], ['Вес, г', 'Вага, г', '5', '5']])}
    finish(O, {'1': dict(name={'2': 'Сверла', '3': 'Свердла'}, desc={'2': '&lt;p&gt;A&lt;/p&gt;', '3': '&lt;p&gt;B&lt;/p&gt;'})})
    assert O['1']['attrs'] == [['Вес, г', 'Вага, г', '5', '5']] and 'Подходят для металла.' in O['1']['desc']['2'] and '<li>Ключ - 2 шт.</li>' in O['1']['desc']['3']; print('ok')
