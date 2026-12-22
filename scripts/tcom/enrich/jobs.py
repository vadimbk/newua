#!/usr/bin/env python3
"""jobs.py <work dir> <out dir> [pids file]: one LLM job per series of Tcom cards whose text needs writing (build.py "llm"), with every
fact the text may use. A series that already has a text in <out>/texts.json gets no job (one LLM run per text). pids file: only series
that hold one of these cards (trial). Writes <out>/jobs.json; the LLM answers series key -> {ru, uk, use_ru, use_uk} (prompt.md)."""
import html, json, os, re, sys

W, OUT = sys.argv[1:3]
ONLY = set(open(sys.argv[3]).read().split()) if len(sys.argv) > 3 else None
F = json.load(open(os.path.join(W, 'facts.json')))
C = json.load(open(os.path.join(OUT, 'cards.json')))
S = json.load(open(os.path.join(OUT, 'series.json')))
TX = json.load(open(os.path.join(OUT, 'texts.json'))) if os.path.exists(os.path.join(OUT, 'texts.json')) else {}


def plain(s, cut=2500):
    s = html.unescape(html.unescape(s or ''))
    s = re.sub(r'(?is)<table.*?</table>', ' ', s)
    s = re.sub(r'(?i)<(br|/p|/li|/h\d|/div)[^>]*>', '\n', s)
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xa0', ' ')
    lines = [re.sub(r'\s+', ' ', l).strip() for l in s.split('\n')]
    return '\n'.join(l for l in lines if l)[:cut]


def attrs_of(pid):
    f = F[pid]; c = C[pid]; seen = {}
    for aid, lg, n, v in f['old_attrs']:
        if lg == 2 and int(aid) not in [int(x) for x in c['del']]: seen[n] = v
    for r in c['add']: seen[r[0]] = r[2]
    return ['%s: %s' % (n, html.unescape(v)) for n, v in seen.items()]


jobs = {}
for key, pids in S.items():
    if key in TX or (ONLY and not ONLY & set(pids)):
        continue
    p = pids[0]; f = F[p]; c = C[p]; s = f.get('site', {})
    jobs[key] = {
        'cards': [{'name_ru': html.unescape(F[x]['name']['2']), 'name_uk': html.unescape(F[x]['name'].get('3', '')), 'code': C[x]['code']} for x in pids],
        'brand': c['brand'],
        'characteristics_ru (shown in the table, do not repeat their values)': attrs_of(p),
        'purpose_ru (known)': c['use'][0] if c['use'] else '', 'purpose_uk (known)': c['use'][1] if c['use'] else '',
        'kit (the script lists it under its own heading, do not list it)': c['kit'][0] if c['kit'] else [],
        'supplier_text_ru': plain(s.get('ru', {}).get('text', '')), 'supplier_text_uk': plain(s.get('uk', {}).get('text', '')),
        'supplier2_text_ru': plain(f.get('tg', {}).get('text_ru', ''), 1500),
        'our_text_ru': plain(f['old_desc'].get('2', '')), 'our_text_uk': plain(f['old_desc'].get('3', '')),
    }
json.dump(jobs, open(os.path.join(OUT, 'jobs.json'), 'w'), ensure_ascii=False, indent=1)
print(len(jobs), 'jobs;', len(TX), 'series have a text already')
