#!/usr/bin/env python3
"""
Build AI Studio prompts for (a) the language check of attribute values and (b) new descriptions of our Technocom cards
whose visible text is shorter than --min characters in either language. Files only.

Inputs: <base>/content/{pages.jsonl,values_<db>.tsv,attrs_<db>.json,export_<db>.json}, <base>/content/cards_<db>.tsv.
Outputs: <base>/desc/v??.txt (values), <base>/desc/d??.txt (descriptions), <base>/desc/cards.json (facts behind each prompt).
Prompt texts are data: scripts/tcom/prompt_values.txt, scripts/tcom/prompt_desc.txt.
Run: python3 -I scripts/tcom/tcom_desc_prompts.py --base=save/tcom --db=ls --min=200
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def visible(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(html.unescape(s)))).strip()


def main():
    a = dict(x[2:].partition('=')[::2] for x in sys.argv[1:])
    b, d, db = a['base'], os.path.join(a['base'], 'desc'), a['db']
    read = lambda p: open(p, encoding='utf-8').read()
    words = json.loads(read(os.path.join(HERE, 'attr_words.json')))
    names = {}
    for line in read(os.path.join(HERE, 'attr_map.tsv')).split('\n')[1:]:
        if line:
            names.setdefault(line.split('\t')[1], line.split('\t')[0])
    rows = []
    for line in read('%s/content/values_%s.tsv' % (b, db)).split('\n'):
        if line:
            attr, ru, uk, n = line.split('\t')
            w = [x for x in re.findall(r'[\u0400-\u04ff]+', ru) if x not in words['units']]
            if w and [ru, uk] not in (words['yes_out'], words['digital_out']):
                rows.append((attr, names.get(attr, attr).split('|')[0], ru, uk))
    size = 280
    for n in range(0, len(rows), size):
        with open('%s/v%02d.txt' % (d, n // size + 1), 'w', encoding='utf-8') as f:
            f.write(read(os.path.join(HERE, 'prompt_values.txt')) + '\n'.join('%d\t%s\t%s\t%s' % ((n + i,) + r[1:]) for i, r in enumerate(rows[n:n + size])) + '\n')
    with open(d + '/values.json', 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False)

    pages = {}
    for line in read(b + '/content/pages.jsonl').split('\n'):
        if line:
            p = json.loads(line)
            pages[p['code'].upper()] = p
    attrs = json.loads(read('%s/content/attrs_%s.json' % (b, db)))
    have = {c['id']: [x for x in c['attrs'] if x['group'] > 0] for c in json.loads(read('%s/content/export_%s.json' % (b, db)))['cards']}
    cards = []
    for line in read('%s/content/cards_%s.tsv' % (b, db)).split('\n'):
        f = line.split('\t')
        if len(f) < 10 or min(len(visible(f[8])), len(visible(f[9]))) >= int(a['min']):
            continue
        p = pages.get(f[1].strip().upper()[4:])
        new = [x[1] if str(x[0]).startswith('new:') else x[1] for x in attrs.get(f[0], {'attrs': []})['attrs']]
        spec = ['%s: %s' % (x, y) for x, y in (p['attrs_ru'] if p else []) if y and y.lower() not in words['no_data'] and y.lower() not in words['no']]
        cards.append({'id': f[0], 'upc': f[1].strip(), 'name': visible(f[6]), 'name_uk': visible(f[7]), 'brand': f[4], 'ours': visible(f[8]) or visible(f[9]),
                      'supplier_name': p['name_ru'] if p else '', 'supplier': p['text_ru'][:1800] if p else '', 'spec': spec, 'values': len(new), 'have': len(have.get(int(f[0]), []))})
    empty = [c for c in cards if not c['supplier'] and not c['ours'] and len(c['spec']) < 2]
    cards = [c for c in cards if c not in empty]
    cards.sort(key=lambda c: (c['name'][:25], c['upc']))             # alike goods together: one style inside a prompt
    size = 10
    for n in range(0, len(cards), size):
        with open('%s/d%02d.txt' % (d, n // size + 1), 'w', encoding='utf-8') as f:
            f.write(read(os.path.join(HERE, 'prompt_desc.txt')) + '\n\n'.join(
                '###%s\nname: %s\nbrand: %s\nsupplier_name: %s\nspec: %s\nour_text: %s\nsupplier_text: %s' % (
                    c['id'], c['name'], c['brand'], c['supplier_name'], '; '.join(c['spec']), c['ours'][:700], c['supplier'].replace('\n', ' / '))
                for c in cards[n:n + size]) + '\n')
    with open(d + '/cards.json', 'w', encoding='utf-8') as f:
        json.dump({c['id']: c for c in cards}, f, ensure_ascii=False)
    print('value pairs %d, cards for a new text %d, without any facts %d: %s' % (len(rows), len(cards), len(empty), ' '.join(c['upc'] for c in empty)))


if __name__ == '__main__':
    main()
