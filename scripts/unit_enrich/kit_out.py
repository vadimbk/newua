#!/usr/bin/env python3
"""kit_out.py <dir> <ls|radioshop>: last step on the plan: kit and purpose leave the attributes and go to the text under their subheadings (Vadym 2026-12-21, lib/kit_purpose.py)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../lib'); import kit_purpose
D, DB = sys.argv[1:3]; f = f'{D}/plan_{DB}.json'; P = json.load(open(f)); A = json.load(open(f'{D}/cards_{DB}.json'))
kit_purpose.finish_plan(P, {p: {l: c['d'][l]['name'] for l in '23'} for p, c in A.items()})
json.dump(P, open(f, 'w'), ensure_ascii=False)
