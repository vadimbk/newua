#!/usr/bin/env python3
"""
AI Studio answers with descriptions -> data for tcom_content_apply.php. Files only.
  <base>/desc/d??.txt.out.txt  new texts: ###id, RU html, ---, UK html (facts in cards.json)
  <base>/desc/l??.txt.out.txt  repaired texts: ###id [direction], html (source and direction in lang.json)
Checks: every number and Latin code of a new text must be in the facts given to the model; RU and UK must have the same
numbers, codes and tags; allowed tags only; a repaired text must keep the numbers, codes and tags of its source.
Output: <base>/desc/desc_data.json, failed ones with the reason in <base>/desc/desc_rejected.tsv.
Run: python3 -I scripts/tcom/tcom_desc_merge.py --base=save/tcom --db=ls
"""
import collections
import glob
import html
import json
import re
import sys

a = dict(x[2:].partition('=')[::2] for x in sys.argv[1:])
d = a['base'] + '/desc/'
LOOK = str.maketrans('\u0430\u0432\u0441\u0435\u043d\u043a\u043c\u043e\u0440\u0442\u0445\u0443', 'abcehkmoptxy')


# stems of the Russian numerals 1-10
WORDS = ['\u043e\u0434\u0438\u043d|\u043e\u0434\u043d\u043e|\u043e\u0434\u043d\u0430', '\u0434\u0432\u0430|\u0434\u0432\u0435|\u0434\u0432\u0443\u0445|\u0434\u0432\u0443\u043c\u044f|\u0434\u0432\u043e\u0439\u043d',
         '\u0442\u0440\u0438(?![\u0430-\u044f])|\u0442\u0440\u0435\u0445|\u0442\u0440\u043e\u0439\u043d', '\u0447\u0435\u0442\u044b\u0440', '\u043f\u044f\u0442\u044c|\u043f\u044f\u0442\u0438', '\u0448\u0435\u0441\u0442\u044c|\u0448\u0435\u0441\u0442\u0438',
         '\u0441\u0435\u043c\u044c|\u0441\u0435\u043c\u0438', '\u0432\u043e\u0441\u0435\u043c\u044c|\u0432\u043e\u0441\u044c\u043c\u0438', '\u0434\u0435\u0432\u044f\u0442\u044c|\u0434\u0435\u0432\u044f\u0442\u0438', '\u0434\u0435\u0441\u044f\u0442\u044c|\u0434\u0435\u0441\u044f\u0442\u0438']


def nums(s):
    return [x.replace(',', '.').rstrip('0').rstrip('.') if re.search('[.,]', x) else x for x in re.findall(r'\d+(?:[.,]\d+)?', html.unescape(s))]


def codes(s):
    return [x.lower() for x in re.findall(r'[A-Za-z]{2,}', html.unescape(re.sub(r'<[^>]+>', ' ', s)))]


def tags(s):
    return re.findall(r'</?[a-z0-9]+', s)


def blocks(path):
    t = open(path, encoding='utf-8').read()
    m = re.search(r'```(?:html)?\s*\n(.*?)\n?```', t, re.S)
    for p in re.split(r'^###', m.group(1) if m else t, flags=re.M)[1:]:
        head, _, body = p.partition('\n')
        yield head.split()[0], body.strip()


cards = json.load(open(d + 'cards.json', encoding='utf-8'))
lang = json.load(open(d + 'lang.json', encoding='utf-8'))
upc = {str(c['id']): c['upc'] for c in json.load(open('%s/content/export_%s.json' % (a['base'], a['db']), encoding='utf-8'))['cards']}
out, bad, seen = {}, [], set()
for f in sorted(glob.glob(d + 'd??.txt.out.txt')):
    for i, body in blocks(f):
        if i not in cards or i in seen:
            bad.append((i, 'unknown or repeated id', f))
            continue
        seen.add(i)
        parts = re.split(r'\n\s*---+\s*\n', body)
        if len(parts) != 2:
            bad.append((i, 'no RU/UK pair', body[:80].replace('\n', ' ')))
            continue
        ru, uk = (p.strip() for p in parts)
        c = cards[i]
        facts = ' '.join((c['name'], c['name_uk'], c['brand'], c['supplier_name'], ' '.join(c['spec']), c['ours'], c['supplier']))
        low = facts.lower().replace('\u0451', '\u0435')
        said = {str(n) for n, w in enumerate(WORDS, 1) if re.search(r'(?<![\u0430-\u044f])(?:%s)' % w, low)}      # "two suction cups" -> 2
        fn, fc = set(nums(facts)) | said, set(codes(facts)) | set(codes(facts.lower().translate(LOOK)))
        why = []
        x = [n for n in nums(ru) if n not in fn]
        if x:
            why.append('numbers not in facts: ' + ' '.join(x))
        x = [w for w in codes(ru) if w not in fc]
        if x:
            why.append('codes not in facts: ' + ' '.join(sorted(set(x))))
        if collections.Counter(nums(ru)) != collections.Counter(nums(uk)):
            why.append('RU/UK numbers differ')
        if tags(ru) != tags(uk):
            why.append('RU/UK tags differ')
        if set(tags(ru)) - {'<p', '</p', '<ul', '</ul', '<li', '</li'}:
            why.append('tags')
        n = len(re.sub(r'<[^>]+>', '', ru))
        if not 90 <= n <= 1100:
            why.append('length %d' % n)
        if why:
            bad.append((i, '; '.join(why), re.sub(r'\s+', ' ', ru)[:400]))
        else:
            out[i] = {'upc': upc[i], 'desc': {'2': ru, '3': uk}, 'attrs': []}
for f in sorted(glob.glob(d + 'l??.txt.out.txt')):
    for i, body in blocks(f):
        if i not in lang or i in seen:
            bad.append((i, 'unknown or repeated id', f))
            continue
        seen.add(i)
        way, src = lang[i]
        why = []
        if collections.Counter(nums(src)) != collections.Counter(nums(body)):
            why.append('numbers differ from the source')
        if tags(src) != tags(body):
            why.append('tags differ from the source')
        if why:
            bad.append((i, '; '.join(why), way))
        else:
            out[i] = {'upc': upc[i], 'fix': {'3' if way == 'ru-uk' else '2': body}, 'attrs': []}
json.dump(out, open(d + 'desc_data.json', 'w', encoding='utf-8'), ensure_ascii=False)
open(d + 'desc_rejected.tsv', 'w', encoding='utf-8').write(''.join('\t'.join(x) + '\n' for x in bad))
print('new %d, repaired %d, rejected %d, not answered yet %d' % (sum('desc' in x for x in out.values()), sum('fix' in x for x in out.values()), len(bad), len(set(cards) | set(lang)) - len(seen)))
print(collections.Counter(re.sub(r':.*|\d+', '', w) for x in bad for w in x[1].split('; ')))
