#!/usr/bin/env python3
"""Print rows of the first sheet of an .xlsx as TSV using only the standard library.
Usage: python3 -I xlsx_rows.py <file.xlsx> [max_rows]"""
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def col_index(ref):
    letters = re.match(r'[A-Z]+', ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def rows(path):
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            shared.append(''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])))
    sheet = sorted(n for n in z.namelist() if n.startswith('xl/worksheets/sheet'))[0]
    for row in ET.fromstring(z.read(sheet)).iter('{%s}row' % NS['m']):
        cells = {}
        for c in row.findall('m:c', NS):
            v = c.find('m:v', NS)
            t = c.get('t')
            if t == 'inlineStr':
                val = ''.join(x.text or '' for x in c.iter('{%s}t' % NS['m']))
            elif v is None:
                val = ''
            elif t == 's':
                val = shared[int(v.text)]
            else:
                val = v.text
            cells[col_index(c.get('r'))] = val
        if cells:
            yield [cells.get(i, '') for i in range(max(cells) + 1)]


if __name__ == '__main__':
    lim = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    for i, r in enumerate(rows(sys.argv[1])):
        print('\t'.join(x.replace('\t', ' ').replace('\n', ' ') for x in r))
        if lim and i + 1 >= lim:
            break
