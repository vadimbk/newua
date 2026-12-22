#!/usr/bin/env python3
"""jobs.py <work dir> <out dir> [texts.json of earlier runs ...]: one LLM job per series (series.json of build.py) with every fact the
text may use. A series that already has a text (<out>/texts.json or the files given) gets no job: one LLM run per text; those texts are
copied into <out>/texts.json, so a new product of a known series takes the series text.
Writes <out>/jobs.json and <out>/prompt.md (the rules). The LLM answers <out>/texts.json: series key -> {ru, uk, use_ru, use_uk}.
A series text names no size or code of one card: the script puts the card's own name in (placeholder {NAME})."""
import html, json, os, re, sys

W, OUT = sys.argv[1:3]
F = json.load(open(os.path.join(W, 'facts.json')))
C = json.load(open(os.path.join(OUT, 'cards.json')))
S = json.load(open(os.path.join(OUT, 'series.json')))
TX = {}
for x in sys.argv[3:] + [os.path.join(OUT, 'texts.json')]:
    if os.path.exists(x):
        TX.update(json.load(open(x)))
TX = {k: v for k, v in TX.items() if k in S}
json.dump(TX, open(os.path.join(OUT, 'texts.json'), 'w'), ensure_ascii=False, indent=1)


def plain(s):
    s = html.unescape(html.unescape(s or ''))
    s = re.sub(r'<table.*?</table>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<img[^>]*>', ' ', s, flags=re.I)
    s = re.sub(r'<(br|/p|/li|/h\d|/div)[^>]*>', '\n', s, flags=re.I)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xa0', ' ')
    lines = [re.sub(r'\s+', ' ', l).strip() for l in s.split('\n')]
    return '\n'.join(l for l in lines if l and not re.match(r'^[-•*✔ ]*[А-ЯЁІЇЄҐA-Z][^:]{1,50}:\s*\S.{0,120}$', l))[:2500]


jobs = {}
for key, pids in S.items():
    if key in TX:
        continue
    p = pids[0]; f = F[p]; c = C[p]; s = f.get('site', {})
    jobs[key] = {
        'cards': [{'pid': x, 'name_ru': html.unescape(F[x]['name']['2']), 'name_uk': html.unescape(F[x]['name']['3']), 'code': C[x]['codes'][0]} for x in pids],
        'brand': c['brand'],
        'category_ru': ' > '.join(s.get('ru', s.get('uk', {})).get('crumbs', [])[2:-1]) if s else '',
        'characteristics_ru (already shown in the table, do not repeat)': [a[0] + ': ' + a[2] for a in c['attrs']],
        'features_ru': [x[0] for x in c['features']], 'features_uk': [x[1] for x in c['features']],
        'purpose_tags_ru': c['use'][0] if c['use'] else '', 'purpose_tags_uk': c['use'][1] if c['use'] else '',
        'kit_items (listed by the script, do not list them)': len(c['kit'][0]) if c['kit'] else 0,
        'supplier_text_ru': plain(s.get('ru', {}).get('desc', '')), 'supplier_text_uk': plain(s.get('uk', {}).get('desc', '')),
        'feed_text_ru': plain(f.get('feed', {}).get('desc', '')), 'feed_text_uk': plain(f.get('feed', {}).get('desc_ua', '')),
        'old_text_ru': plain(f['old_desc'].get('2', '')), 'old_text_uk': plain(f['old_desc'].get('3', '')),
        'maker_site_en': [{'title': t['title'], 'lines': t['head'][:12]} for t in f.get('toptul', [])][:2],
    }
json.dump(jobs, open(os.path.join(OUT, 'jobs.json'), 'w'), ensure_ascii=False, indent=1)
print(len(jobs), 'jobs;', len(TX), 'series have a text already')
