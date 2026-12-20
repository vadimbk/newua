#!/usr/bin/env python3
"""Last pass: sentences that still hold a word of the other language. Usage: words_fix.py plan | words_fix.py build <ls|prod>
plan  - units (kind "fix") from data/now_prod.jsonl, sentence = piece of one text node, no tags inside
build - data/words_out_<site>.json in the out.json format from data/now_<site>.jsonl and the accepted answers"""
import json, sys, re, html, collections
from lang import *
COL = {'n': 'name', 't': 'meta_title', 'm': 'meta_description', 'd': 'description'}
KEEP = {'экстрх'}
def bad(t, L):
    bl = RU if L == '3' else UK
    return [w for w in words(html.unescape(t)) if len(w) > 2 and bl.search(w) and w not in KEEP]
def pieces(h):
    """[(is_text, piece)]: text nodes cut into sentences"""
    for x in re.split(r'(<!--.*?-->|<style\b.*?</style>|<[^>]+>)', h, flags=re.S):
        if x.startswith('<'): yield False, x; continue
        for s in re.split(r'(?<=[.;!?])(\s+)', x): yield True, s
def rows(site):
    for l in open(D + 'now_%s.jsonl' % site, encoding='utf8'): yield json.loads(l)
def main():
    if sys.argv[1] == 'plan':
        U = json.load(open(D + 'units.json')); top = max(u['id'] for u in U); reg = {}
        for r in rows('prod'):
            L = str(r['l']); d = 'uk' if L == '3' else 'ru'
            for f in 'ntmd':
                for t, s in pieces(r[f]):
                    if t and bad(s, L):
                        z = html.unescape(re.sub(r'\s+', ' ', s)).strip()
                        if d + '|' + z not in reg: top += 1; reg[d + '|' + z] = top; U.append({'id': top, 'dir': d, 'kind': 'fix', 'text': z})
        json.dump(U, open(D + 'units.json', 'w'), ensure_ascii=False); json.dump(reg, open(D + 'words_reg.json', 'w'), ensure_ascii=False)
        print('units', len(reg), 'chars', sum(map(len, reg))); return
    site = sys.argv[2]; reg = json.load(open(D + 'words_reg.json')); T = json.load(open(D + 'done.json')); T.update(json.load(open(D + 'manual.json'))); out = {}; miss = []
    for r in rows(site):
        L = str(r['l']); d = 'uk' if L == '3' else 'ru'; k = '%s/%s' % (r['i'], L)
        for f, c in COL.items():
            if not any(bad(s, L) for t, s in pieces(r[f]) if t): continue
            v = ''
            for t, s in pieces(r[f]):
                if t and bad(s, L):
                    i = reg.get(d + '|' + html.unescape(re.sub(r'\s+', ' ', s)).strip())
                    if i is None or str(i) not in T: miss.append((k, f, s[:80])); v += s; continue
                    n = html.escape(re.sub('([Шш])урупокрут', r'\1уруповерт', html.unescape(T[str(i)])), quote=False)
                    if f != 'd': n = n.replace('"', '&quot;')
                    v += re.match(r'\s*', s).group(0) + n + re.search(r'\s*$', s).group(0)
                else: v += s
            if v != r[f]: out.setdefault(k, {})[c] = {'old': r[f], 'new': v}
    json.dump(out, open(D + 'words_out_%s.json' % site, 'w'), ensure_ascii=False); print(site, 'cards', len(out), 'fields', sum(map(len, out.values())), 'without answer', len(miss), miss[:5])
main()
