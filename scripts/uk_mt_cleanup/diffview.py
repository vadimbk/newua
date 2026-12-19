#!/usr/bin/env python3
"""Compact review of changes_<kind>.tsv: per change only the changed word spans "old -> new" (flags shown).
Usage: python3 diffview.py <td|attr> [min_id]"""
import sys, difflib
kind = sys.argv[1]; lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0
for l in list(open('changes_%s.tsv' % kind, encoding='utf-8'))[1:]:
    c = l.rstrip('\n').split('\t')
    if int(c[0]) <= lo: continue
    a, b = c[2].split(' '), c[3].split(' '); parts = []
    for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if t != 'equal': parts.append('%s→%s' % (' '.join(a[i1:i2]) or '∅', ' '.join(b[j1:j2]) or '∅'))
    print(c[0] + (' ' + c[1] if c[1] else '') + ': ' + ' | '.join(parts)[:200])
