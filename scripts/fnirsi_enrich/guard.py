#!/usr/bin/env python3
"""guard.py <work dir> <fresh dump.json>: stop (exit 1) when a card of content.json differs from dump_ls_first.json in texts,
attributes or photos: a parallel session changed it after the facts were read (mass write guard)."""
import json, sys
W, F = sys.argv[1:3]
A = json.load(open(W + '/dump_ls_first.json')); B = json.load(open(F)); C = json.load(open(W + '/content.json')); bad = []
for p in C:
    for k in ('desc', 'attrs', 'images', 'image'):
        if A[p][k] != B[p][k]: bad.append((p, k))
print(len(C), 'cards compared,', len(bad), 'differ', bad[:20])
sys.exit(1 if bad else 0)
