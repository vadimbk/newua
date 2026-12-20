#!/usr/bin/env python3
"""
Merge the AI Studio answers of the Ukrainian title check into data for tcom_content_apply.php. Files only.
A corrected title is taken only when its numbers and Latin codes are those of our Russian title or of our old Ukrainian one;
everything else goes to rejected.tsv for a look by hand.
Run: python3 -I scripts/tcom/tcom_titles_merge.py --base=save/tcom
"""
import collections
import glob
import html
import json
import re
import sys

base = dict(x[2:].partition('=')[::2] for x in sys.argv[1:])['base'] + '/titles/'
LOOK = str.maketrans('\u0410\u0412\u0421\u0415\u041d\u041a\u041c\u041e\u0420\u0422\u0425\u0430\u0441\u0435\u043e\u0440\u0445\u0443', 'ABCEHKMOPTXaceopxy')


def codes(s):
    """Numbers and Latin tokens; single letters ignored, Cyrillic lookalikes next to digits folded."""
    s = html.unescape(html.unescape(s)).lower()
    s = re.sub(r'(?<=\d)[\u0430-\u044f](?=[\d\W]|$)|(?<![\u0400-\u04ff])[\u0430-\u044f](?=\d)', lambda m: m.group(0).upper().translate(LOOK).lower(), s)
    return collections.Counter(x for x in re.findall(r'[a-z]+|\d+', s) if len(x) > 1 or x.isdigit())


rows = {}
for line in open(base + 'titles_before.tsv', encoding='utf-8'):
    f = line.rstrip('\n').split('\t')
    rows[f[0]] = f
good, bad, unknown, same = {}, [], 0, 0
for name in sorted(glob.glob(base + 't??.txt.out.txt')):
    asked = {l.split('\t')[0] for l in open(name[:-8], encoding='utf-8') if '\t' in l}
    for line in open(name, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if len(f) < 2 or f[0] not in rows:
            continue
        if f[0] not in asked:
            unknown += 1
            continue
        r, new = rows[f[0]], re.sub(r'\s+', ' ', f[-1]).strip()
        if new == r[3].strip():
            same += 1
            continue
        why = ''
        if codes(new) not in (codes(r[2]), codes(r[3])):
            why = 'codes'
        elif re.search('[\u044b\u044d\u044a\u0451]', new.lower()):
            why = 'russian letters'
        elif re.search('[\u00ab\u00bb\u201c\u201d\u201e\u2019]', new):
            why = 'typographic quotes'
        elif len(new) < 0.6 * len(r[3]) or len(new) > 1.6 * len(r[3]) + 10:
            why = 'length'
        if why:
            bad.append((f[0], r[1], why, r[2], r[3], new))
        else:
            good[f[0]] = {'upc': r[1], 'desc': None, 'attrs': [], 'name_uk': new}
json.dump(good, open(base + 'titles_data.json', 'w', encoding='utf-8'), ensure_ascii=False)
open(base + 'rejected.tsv', 'w', encoding='utf-8').write(''.join('\t'.join(x) + '\n' for x in bad))
print('answers %d files, accepted %d, rejected %d %s, same %d, ids of another file %d' % (
    len(glob.glob(base + 't??.txt.out.txt')), len(good), len(bad), dict(collections.Counter(x[2] for x in bad)), same, unknown))
