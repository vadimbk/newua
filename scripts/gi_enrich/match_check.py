#!/usr/bin/env python3
"""match_check.py <batch dirs...>: an answer must be about its own product: at least one stem (5 letters) of the words of the card
names or of the last category level must appear in the RU text. Prints the answers that fail (agents once wrote into a wrong folder)."""
import json, re, sys
STOP = {'набор', 'набір', 'toptul', 'профе', 'универ', 'комплект'}
for d in sys.argv[1:]:
    try:
        J = json.load(open(d + '/jobs.json')); T = json.load(open(d + '/texts.json'))
    except Exception:
        continue
    for k, j in J.items():
        t = T.get(k)
        if not t:
            continue
        src = ' '.join(c['name_ru'] for c in j['cards']) + ' ' + (j.get('category_ru') or '').split('>')[-1]
        stems = {w[:5].lower() for w in re.findall(r'[А-Яа-яЁёA-Za-z]{5,}', src)} - STOP
        txt = re.sub('<[^>]+>', ' ', t['ru']).lower()
        hit = [s for s in stems if s in txt]
        if not hit:
            print('%s\t%s\t%s' % (d, j['cards'][0]['name_ru'][:70], txt[:90]))
