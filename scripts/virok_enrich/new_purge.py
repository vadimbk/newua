#!/usr/bin/env python3
"""new_purge.py <cache root> <content.json> [delete]: LSCache entries the new VIROK cards make stale: category pages of their categories (tag C_<id>),
the VIROK brand page (M_711), the home page, and pages of the new products themselves (P_<id>). Without "delete" it only counts."""
import json, os, re, sys, collections
root, cf = sys.argv[1:3]; C = json.load(open(cf)); P = set(C); CAT = {str(c['create']['category_id']) for c in C.values()}; n = collections.Counter()
for d, _, fs in os.walk(root):
    for f in fs:
        p = os.path.join(d, f)
        try: h = open(p, 'rb').read(6000)
        except OSError: continue
        if not h.startswith(b'LSCH'): continue
        n['entries'] += 1; why = ''
        if {x.decode() for x in re.findall(rb'C_(\d+)', h)} & CAT: why = 'category'
        elif re.search(rb'M_711(?!\d)', h): why = 'brand'
        elif b'page_common_home' in h: why = 'home'
        elif {x.decode() for x in re.findall(rb'P_(\d+)', h)} & P: why = 'product'
        if why:
            n[why] += 1
            if len(sys.argv) > 3 and sys.argv[3] == 'delete': os.remove(p); n['deleted'] += 1
print(dict(n))
