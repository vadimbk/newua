#!/usr/bin/env python3
"""Build content jobs from facts/*.json (exact matches only) + dump_before.json + cat_names.json.
usage: jobs.py <out dir> <facts file> [<facts file> ...]   -> <out dir>/jobs.json, ids.txt"""
import json, re, sys, html, os
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
out_dir = sys.argv[1]; os.makedirs(out_dir, exist_ok=True)
D = json.load(open(B + 'dump_before.json'))
CN = json.load(open(B + 'cat_names.json')) if os.path.exists(B + 'cat_names.json') else {}
SECT = re.compile(r'<h2>(Назначение|Призначення|Комплектация|Комплектація|Упаковка|Пакування)</h2>.*', re.S)

def prose(t):
    t = html.unescape(t or '')
    return SECT.sub('', t).strip()

jobs = {}
for fn in sys.argv[2:]:
    for pid, f in json.load(open(fn)).items():
        if not f.get('exact') or pid not in D:
            continue
        c = D[pid]
        jobs[pid] = {'name': c['name'], 'cur_text_ru': prose(c['desc'].get('2')), 'cur_text_uk': prose(c['desc'].get('3')),
                     'cur_attrs': [[a[0], a[1], a[2], html.unescape(a[3]), html.unescape(a[4])] for a in c['attrs']],
                     'cat_names': CN.get(pid, [])[:80],
                     'src': {'url': f['url'], 'row': f.get('row', ''), 'specs': f.get('specs', []),
                             'features': f.get('features', '')[:7000], 'specs_text': f.get('specs_text', '')[:7000], 'kit_allowed': bool(f.get('kit')) or bool(f.get('kit_allowed')),
                             'kit_page': f.get('kit') or f.get('kit_page') or [], 'note': f.get('why', '')}}
json.dump(jobs, open(out_dir + '/jobs.json', 'w'), ensure_ascii=False, indent=1)
open(out_dir + '/ids.txt', 'w').write('\n'.join(jobs) + '\n')
print(len(jobs), 'jobs')
