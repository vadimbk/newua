#!/usr/bin/env python3
"""jobs_txt.py <batch dir>: jobs.json -> jobs.txt for reading by an agent: one fact per line, long texts wrapped at 150 characters
(the Read view cuts lines of about 1100 characters, seen 2026-12-22). Job keys stay exact on their own line "JOB: <key>"."""
import json, sys, textwrap
d = sys.argv[1]; J = json.load(open(d + '/jobs.json')); out = []
for k, v in J.items():
    out.append('=' * 20); out.append('JOB: ' + k)
    for f, x in v.items():
        if isinstance(x, list):
            out.append(f + ':')
            for y in x:
                out += ['  - ' + l for l in textwrap.wrap(json.dumps(y, ensure_ascii=False) if not isinstance(y, str) else y, 150)] or ['  -']
        elif isinstance(x, str):
            out.append(f + ':'); out += ['  ' + l for p in x.split('\n') for l in (textwrap.wrap(p, 150) or [''])]
        else:
            out.append('%s: %s' % (f, x))
open(d + '/jobs.txt', 'w').write('\n'.join(out) + '\n')
