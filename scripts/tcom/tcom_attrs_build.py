#!/usr/bin/env python3
"""
Build the attribute data for our Technocom cards from the parsed supplier pages. Files only, no DB.

Inputs : <base>/content/pages.jsonl (tcom_pages_parse.py), <base>/content/export_<db>.json (tcom_content_apply.php export),
         scripts/tcom/attr_map.tsv (supplier attribute -> our attribute), optional scripts/tcom/attr_value_fix.tsv
         (attribute, RU, UK, corrected RU, corrected UK; made by tcom_values_merge.py from the language check).
Outputs: <base>/content/attrs_<db>.json for tcom_content_apply.php, values_<db>.tsv (every distinct value pair, for review),
         report_<db>.tsv (what was left out and why).

Rules: numbers lose the unit when the attribute name has it; "no" answers and "no data" are not written; an attribute the
card already has (or its synonym) stays; length, pack size and colour must agree with our own card name; a card whose name
has little in common with the supplier name is skipped as a probable wrong code.
Run: python3 -I scripts/tcom/tcom_attrs_build.py --base=save/tcom --db=ls
"""
import collections
import difflib
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WRONG_LINKS = {'28-3863', '40-0018', '13-0475', '50-0352'}          # see tcom_stock_sync.php
# the same goods under different words, compared by hand 2026-12-20: the name check does not apply
SAME_GOODS = {'1-0375', '1-0377', '1-0378', '1-0379', '13-0710', '14-0163', '14-0210', '14-0213'}
SYNONYMS = [{2721, 464}, {24, 1291, 1221}, {263, 2476}, {1181, 1450, 1501, 109}, {2649, 1556}, {2749, 1551}, {4423, 3171, 1649, 299, 2049},
            {30, 3208}, {34, 1411}, {35, 1683}, {1263, 1384, 188, 1532, 2753}, {1469, 1374}, {1714, 622, 1868}, {1191, 290}, {1143, 1141},
            {1147, 2025}, {2721, 152}]
W = json.loads(open(os.path.join(HERE, 'attr_words.json'), encoding='utf-8').read())   # Russian/Ukrainian words used by the rules


def key(s):
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def digits(s):
    return sorted(re.findall(r'\d+', s))


def parts(v):
    return [x for x in (key(p).strip(' .') if not re.search(r'\d\.$', key(p)) else key(p) for p in v.split(';')) if x]


def number(v, unit):
    """'0.5 мм' -> '0,5'; None when the value is not a plain number or range in that unit."""
    m = re.match(r'^([<>]?\s*\d+(?:[.,]\d+)?(?:\s*[-\u2013~\u2026]+\s*\d+(?:[.,]\d+)?)?)\s*(?:%s)?\.?$' % (re.escape(unit) if unit else ''), v, re.I)
    return re.sub(r'\s*[\u2013~\u2026]\s*', '-', m.group(1)).replace('.', ',') if m else None


def convert(kind, unit, attr, values):
    """Supplier value parts -> (attribute, list of language-neutral or RU parts, is_flag); None = nothing to write."""
    low = [v.lower() for v in values]
    if not values or all(v in W['no_data'] for v in low):
        return None
    values = [v for v, l in zip(values, low) if l not in W['no_data']]
    if kind in ('flag', 'digital'):
        yes = [v for v in values if v.lower() not in W['no']]
        if not yes:
            return None
        if all(v.lower() in W['yes'] for v in yes):
            return attr, ['@digital' if kind == 'digital' else '@yes']
        return attr, yes
    if kind == 'pins':
        return attr, [W['pins'].get(v.lower(), re.sub(W['pair_strip'], '', v, flags=re.I)) for v in values]
    if kind in ('len', 'weight'):
        for u, a in W[kind]:
            n = [number(v, u) if re.search(r'[^\W\d_]', v) else None for v in values]
            if all(n):
                return a, n
        return None
    if kind == 'litre':
        out = []
        for v in values:
            n, ml = number(v, W['l']), number(v, W['ml'])
            if ml and re.search(W['ml'], v):
                n = ('%g' % (float(ml.replace(',', '.')) / 1000)).replace('.', ',')
            if not n:
                return None
            out.append(n)
        return attr, out
    if kind == 'num':
        n = [number(v, unit) for v in values]
        return (attr, n) if all(n) else (attr, values)
    return attr, values


def main():
    a = dict(x[2:].partition('=')[::2] for x in sys.argv[1:])
    d = os.path.join(a['base'], 'content')
    pages = {}
    with open(os.path.join(d, 'pages.jsonl'), encoding='utf-8') as f:
        for line in f:
            p = json.loads(line)
            pages[p['code'].upper()] = p
    with open(os.path.join(d, 'export_%s.json' % a['db']), encoding='utf-8') as f:
        cards = json.load(f)['cards']
    amap = {}
    for line in open(os.path.join(HERE, 'attr_map.tsv'), encoding='utf-8').read().split('\n')[1:]:
        if line:
            n, t, k, u = (line + '\t\t').split('\t')[:4]
            amap[n] = (int(t) if t.isdigit() else t, k, u)
    checked = {}
    if os.path.exists(os.path.join(HERE, 'attr_value_fix.tsv')):
        for line in open(os.path.join(HERE, 'attr_value_fix.tsv'), encoding='utf-8').read().split('\n')[1:]:
            if line:
                t, ru, uk, ru2, uk2 = line.split('\t')
                checked[t, ru, uk] = [ru2, uk2]

    # supplier RU name -> UK name by co-occurrence (the two tables are sorted differently)
    cr, cu, co = collections.Counter(), collections.Counter(), collections.Counter()
    for p in pages.values():
        r, u = {x for x, _ in p['attrs_ru']}, {x for x, _ in p['attrs_uk']}
        cr.update(r), cu.update(u)
        co.update((x, y) for x in r for y in u)
    pair = {}
    fold = lambda t: t.lower().translate(str.maketrans('\u0456\u0457\u0454\u044b\u044d\u0451', '\u0438\u0438\u0435\u0438\u0435\u0435'))
    for (x, y), n in co.items():
        # attributes that always come together score the same, so the likeness of the names decides between them
        s = n * n / (cr[x] * cu[y]) + 0.5 * difflib.SequenceMatcher(None, fold(x), fold(y)).ratio()
        if s > pair.get(x, (0, ''))[0]:
            pair[x] = (s, y)

    # RU value -> UK value votes over all products
    votes = collections.defaultdict(collections.Counter)
    for p in pages.values():
        uk = dict(p['attrs_uk'])
        for n, v in p['attrs_ru']:
            t = amap[n][0] if n in amap else n if any(n in z[:2] for z in W['pairs']) else None
            if t is not None and n in pair and pair[n][1] in uk:
                r, u = parts(v), parts(uk[pair[n][1]])
                if len(r) == len(u):
                    for x, y in zip(r, u):
                        if digits(x) == digits(y):
                            votes[t, x][y] += 1

    data, seen, report, left = {}, collections.Counter(), [], collections.Counter()

    def skip(c, why, what=''):
        left[why] += 1
        report.append('\t'.join((str(c['id']), c['upc'], why, what)))

    def translate(attr, ru):
        if ru == '@yes':
            return W['yes_out']
        if ru == '@digital':
            return W['digital_out']
        if all(x in W['units'] for x in re.findall(r'[\u0400-\u04ff]+(?:/[\u0400-\u04ff]+)?', ru)):
            return ru, ru                                           # no words, or only units spelled the same way
        v = votes.get((attr, ru))
        return ru, v.most_common(1)[0][0] if v else ''

    for c in cards:
        code = c['code'].upper()
        new_moves = []
        have = {x['id'] for x in c['attrs'] if x['group'] > 0}
        for s in SYNONYMS[:-1]:
            if s & have:
                have = have | s
        out = []
        for x in c['attrs']:                                         # attributes without a group are never shown: move them
            t = W['hidden'].get(str(x['id'])) if x['group'] == 0 else None
            if t is None or not x['ru'] or not x['uk']:
                continue
            attr, kind, unit = t
            r, u = convert(kind, unit, attr, parts(x['ru'])), convert(kind, unit, attr, parts(x['uk']))
            if not r or not u or r[0] != u[0]:
                r, u = (24 if attr == 24 else attr, [x['ru']]), (attr, [x['uk']])
                if not isinstance(attr, int):
                    continue
            if r[0] in have:
                new_moves.append(x['id'])
                continue
            have.add(r[0])
            new_moves.append(x['id'])
            out.append([r[0], ' / '.join(r[1]), ' / '.join(u[1])])
        p = pages.get(code)
        if p and code not in WRONG_LINKS:
            tok = lambda s: set(re.findall(r'[a-z\u0400-\u04ff]{3,}|\d+(?:[.,]\d+)?', html.unescape(html.unescape(s)).lower().replace('\u0451', '\u0435')))
            x, y = tok(c['name']), tok(p['name_ru'])
            if code not in SAME_GOODS and x and y and len(x & y) / min(len(x), len(y)) < 0.3:
                skip(c, 'name_differs', c['name'] + ' | ' + p['name_ru'])
                p = None
        elif code in WRONG_LINKS:
            p = None
        if p:
            name = html.unescape(html.unescape(c['name'])).lower().replace('\u0451', '\u0435')
            rows = dict(p['attrs_ru'])
            kinds = [v.lower() for v in parts(rows.get(W['type_name'], ''))]
            is_conn = bool(kinds) and all(v in W['conn'] for v in kinds)
            for n, v in p['attrs_ru']:
                if n not in amap:
                    if any(n in z[:2] for z in W['pairs']):
                        continue
                    if v and v.lower() not in W['no_data']:
                        left['no attribute: ' + n] += 1
                    continue
                attr, kind, unit = amap[n]
                vals = parts(v)
                if kind == 'type' and is_conn:
                    conn = [z for z in parts(rows.get(W['conn_name'], '')) if z.lower() not in W['no_data']]
                    if conn:
                        continue                                     # written together with the connector name below
                    attr = 2721
                r = convert('text' if kind in ('type', 'conn') else kind, unit, attr, vals)
                if not r:
                    continue
                attr, vals = r
                if attr in have:
                    continue
                t = [translate(amap[n][0] if kind not in ('len', 'weight') else attr, z) for z in vals]
                if any(z is None or not z[1] for z in t):
                    skip(c, 'no_uk_value', '%s = %s' % (n, v))
                    continue
                ru, uk = ' / '.join(z[0] for z in t), ' / '.join(z[1] for z in t)
                if kind == 'conn' and is_conn and len(kinds) == 1:
                    ru, uk = '%s (%s)' % (ru, kinds[0]), '%s (%s)' % (uk, W['conn'][kinds[0]])
                if attr == 1263 or attr == 1614:
                    m = re.findall(W['metres'], name)
                    if m and ru.replace(',', '.') not in [z.replace(',', '.') for z in m]:
                        skip(c, 'length_differs', '%s | %s' % (c['name'], ru))
                        continue
                if attr == 1469 and not re.search(r'(?<!\d)%s(?!\d)' % re.escape(ru), name):
                    skip(c, 'pack_not_in_name', '%s | %s' % (c['name'], ru))
                    continue
                if attr == 2645:
                    ours = {k for k, s in W['colours'].items() if re.search(s, name)}
                    theirs = {k for k, s in W['colours'].items() if re.search(s, ru.lower().replace('\u0451', '\u0435'))}
                    if ours and theirs and not ours & theirs:
                        skip(c, 'colour_differs', '%s | %s' % (c['name'], ru))
                        continue
                have.add(attr)
                for s in SYNONYMS[:-1]:
                    if attr in s:
                        have |= s
                out.append([attr, ru, uk])
            for one, two, attr in W['pairs']:                        # cables with a connector on each end
                v = [[z for z in parts(rows.get(n, '')) if z.lower() not in W['no_data']] for n in (one, two)]
                if attr in have or not v[0] or not v[1]:
                    continue
                t = [[translate(one if z is v[0] else two, y) for y in z] for z in v]
                if any(y is None or not y[1] for z in t for y in z):
                    skip(c, 'no_uk_value', '%s = %s / %s' % (one, v[0], v[1]))
                    continue
                ru, uk = (' / '.join(', '.join(y[i] for y in z) for z in t) for i in (0, 1))
                have.add(attr)
                out.append([attr, ru, uk])
        if not p and code not in pages:
            skip(c, 'no_page')
        out = [[attr] + checked.get((str(attr), ru, uk), [ru, uk]) for attr, ru, uk in out]
        out = [x for x in out if x[1] != '-']                     # '-' in the fix table: contradictory supplier value
        for attr, ru, uk in out:
            seen[attr, ru, uk] += 1
        if out or new_moves:
            data[c['id']] = {'upc': c['upc'], 'desc': None, 'attrs': out, 'drop': new_moves}
    with open(os.path.join(d, 'attrs_%s.json' % a['db']), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    with open(os.path.join(d, 'values_%s.tsv' % a['db']), 'w', encoding='utf-8') as f:
        f.write(''.join('%s\t%s\t%s\t%d\n' % (k + (n,)) for k, n in sorted(seen.items(), key=lambda z: (str(z[0][0]), -z[1]))))
    with open(os.path.join(d, 'report_%s.tsv' % a['db']), 'w', encoding='utf-8') as f:
        f.write('\n'.join(report) + '\n')
    print('cards %d, with changes %d, attributes %d, hidden rows to drop %d, distinct values %d' % (
        len(cards), len(data), sum(len(x['attrs']) for x in data.values()), sum(len(x['drop']) for x in data.values()), len(seen)))
    print('left out: ' + ', '.join('%s %d' % x for x in left.most_common(40)))


if __name__ == '__main__':
    main()
