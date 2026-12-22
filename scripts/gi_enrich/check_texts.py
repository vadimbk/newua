#!/usr/bin/env python3
"""check_texts.py <jobs.json> <texts.json>: script check of LLM answers (no LLM). Prints one line per problem:
missing answer, empty text, html other than <p>/<strong>, a number that is a value of the characteristics, typographic quotes or dashes,
Russian letters ы/э/ъ/ё in Ukrainian, forbidden words (наявність, повинно, лучший ...), a purpose sentence without purpose tags."""
import json, re, sys

J = json.load(open(sys.argv[1])); T = json.load(open(sys.argv[2]))
TYPO = re.compile('[\u00ab\u00bb\u201c\u201d\u201e\u2018\u2019\u2013\u2014\u2026]')
BAD_RU = re.compile(r'\bлучш(?:ий|ая|ее|ие|их|ей)\b|незаменим|высокое качество|высококачествен|в нашем магазин|доставк|купить|цена|гаранти', re.I)
BAD_UK = re.compile(r'наявн|повинн|найкращ|незамінн|висока якість|у нашому магазин|доставк|купити|ціна|гаранті', re.I)
n = 0


def out(k, msg):
    global n
    n += 1
    print('%s\t%s' % (k, msg))


for k, j in J.items():
    t = T.get(k)
    if not t:
        out(k, 'missing'); continue
    chars = ' '.join(j.get('characteristics_ru (already shown in the table, do not repeat)', []))
    vals = set(re.findall(r'\d+(?:[.,]\d+)?', chars)) - {'1', '2', '3', '4', '5', '6', '7', '8', '9', '0'}
    names = ' '.join(c['name_ru'] for c in j['cards'])
    for f in ('ru', 'uk'):
        h = (t.get(f) or '').strip()
        if len(re.sub('<[^>]+>', '', h)) < 120:
            out(k, f + ' short or empty')
        if re.search(r'<(?!/?(p|strong)>)', h):
            out(k, f + ' html tag')
        if TYPO.search(h + t.get('use_' + f, '')):
            out(k, f + ' typographic character')
        for d in re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'(?:IEC|ANSI|ISO|DIN|EN|IP|ГОСТ|ДСТУ|S)\s?[\d.]+', ' ', re.sub('<[^>]+>', '', h))):
            if d in vals and d not in names:
                out(k, f + ' value from characteristics: ' + d)
        if (BAD_RU if f == 'ru' else BAD_UK).search(h):
            out(k, f + ' forbidden word: ' + (BAD_RU if f == 'ru' else BAD_UK).search(h).group(0))
    if re.search('[ыэъё]', t.get('uk', '') + t.get('use_uk', ''), re.I):
        out(k, 'uk has Russian letters')
    if not j.get('purpose_tags_ru') and (t.get('use_ru') or t.get('use_uk')):
        out(k, 'purpose without tags')
    if j.get('purpose_tags_ru') and not (t.get('use_ru') and t.get('use_uk')):
        out(k, 'purpose missing')
print('answers', len(T), 'jobs', len(J), 'problems', n, file=sys.stderr)
