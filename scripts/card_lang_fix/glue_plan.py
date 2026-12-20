#!/usr/bin/env python3
"""Build data/desc_words/plan_<ls|prod>.json for words glued to a Latin word without a space (hand-checked list, 2026-12-20).
Units and symbols such as Uvh, Vpp, 3xUSB, 14mmX1/4 are right as they are and are not listed. Usage: glue_plan.py <ls|prod> <dump.jsonl of desc_dump.php>"""
import json, re, sys, os, collections
H = os.path.dirname(os.path.abspath(__file__)); F = ('name', 'meta_title', 'meta_description', 'description', 'tag')
# a space between the two parts
GLUED = '''ABS|пластику TPU|пластика BOSCH|по CGKB|Двигуни TDI|Дизельний 0DD|Ефективний 0DD|Эффективное 0IW|Эффективное 0RS|Ефективний 0RS|Эффективный FIX|имеет Tcom|Микрофонные Вт|CE Гнездо|USB
контактами|LiitoKala мм|CCA мм|TCT мм|L масла|YATO насадки|HEX пайки|SMD плата|Pro платформа|AOYUE продукта|HT2E пістолети|RT распорка|YATO станции|YIHUA функція|Trigger'''.split()
R = [(re.compile('%s%s(?=%s)' % ('' if a[0] == '0' else r'(?<![A-Za-zА-Яа-яіїєґІЇЄҐ])', a, b)), a + ' ', 0) for a, b in (x.split('|') for x in GLUED)]
# more than a space: a stray letter, a lost sentence border, a preposition that belongs to the next word
R += [(re.compile(a), b, l) for a, b, l in (
    (r'(\d)\s?грамм(?=DIN|Joiners|Stanley)', r'\1 грамм ', 2), (r'(\d)\s?грамм(?=DIN|Joiners|Stanley)', r'\1 грамів ', 3),
    (r'(\d)грамм(?=din|joiners|stanley)', r'\1 грамм, ', 2), (r'(\d)грамм(?=din|joiners|stanley)', r'\1 грамів, ', 3),
    (r'Rescedseчастий відгук\)', 'Response (частотний відгук) та Enhanced Response (розширений частотний відгук)', 3), (r'Tcomалл', 'Tcom', 3),
    (r'ммxсечение', 'мм, сечение', 2), (r'Lдвойной предохранитель', 'Двойной предохранитель', 2), (r'NТорцевые', 'Торцевые', 2), (r'NТорцеві', 'Торцеві', 3),
    (r'White[в](&lt;/strong&gt;|</strong>) ', r'White\1 в ', 0), (r'OneAccuГоловок 18V', 'OneAccuSystem 18V', 2), (r'kHzТемпература', 'kHz. Температура', 0),
    (r'(0-750 В|0-1000 В|10 A)Измерение', r'\1. Измерение', 2), (r'0-2 M(Ω|&Omega;|&amp;Omega;)Проверка', r'0-2 M\1. Проверка', 2))]
if __name__ == '__main__':
    site, dump = sys.argv[1:3]; P = []; used = collections.Counter()
    for line in open(dump, encoding='utf8'):
        j = json.loads(line); l = int(j['language_id'])
        for f in F:
            o = t = j.get(f) or ''
            for i, (r, b, w) in enumerate(R):
                if w in (0, l):
                    t, c = re.subn(r, b, t); used[i] += c
            if t == o: continue
            if f not in ('description', 'tag') and len(t) > 255: t = re.sub(r'[\s,;:(/&-]+\S*$', '', t[:256])
            P.append([int(j['product_id']), f, o, t, l])
    os.makedirs(H + '/data/desc_words', exist_ok=True); json.dump(P, open(f'{H}/data/desc_words/plan_{site}.json', 'w'), ensure_ascii=False)
    print(site, 'plan', len(P), dict(collections.Counter((x[4], x[1]) for x in P)), 'cards', len({x[0] for x in P}), 'rules without a match', [R[i][1] for i in range(len(R)) if not used[i]])
