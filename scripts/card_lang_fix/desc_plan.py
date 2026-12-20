#!/usr/bin/env python3
"""Build data/desc_words/plan_<ls|prod>.json = [[product_id, field, old, new], ...] for the Ukrainian texts (name, meta_title, meta_description, description).
Two passes over the text nodes only (tags, attributes and entities stay as they are): phrase rules (desc_rules.py), then the reviewed word map desc_words_map.json.
Usage: desc_plan.py <ls|prod> <dump.jsonl: rows of oc_product_description for languages 2 and 3>"""
import json, re, sys, os, html, collections, multiprocessing as mp
from desc_rules import rules
import lang
D = os.path.dirname(os.path.abspath(__file__)) + '/data/desc_words/'
F = ('name', 'meta_title', 'meta_description', 'description')
# a tag, stored raw or escaped (once or twice)
TAG = re.compile(r'(<[^>]*>|&lt;(?:(?!&gt;).)*?&gt;)', re.S)
AP = r"(?:['\u2019\u02bc]|&(?:amp;)?(?:#0?39|rsquo|apos);)"
L = 'A-Za-zА-Яа-яіїєґёІЇЄҐЁ'
W = re.compile(r"&(?:amp;)?(?:#\d+|\w+);|[%s]+(?:%s[%s]+)*" % (L, AP, L))
plain = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', html.unescape(h or ''))))
def words_fix(t, M):
    """map words; the context keys "<prev word" and "word next>" (made by desc_map.py) win over the plain word"""
    T = [m for m in W.finditer(t) if m.group(0)[0] != '&']; K = [re.sub(AP, "'", lang.cyrfix(m.group(0))).lower() for m in T]; out = []; at = 0
    for i, m in enumerate(T):
        s, k = m.group(0), K[i]
        n = (i and M.get('<' + K[i - 1] + ' ' + k)) or (i + 1 < len(K) and M.get(k + ' ' + K[i + 1] + '>')) or M.get(k)
        if not n or n == k: continue
        a = re.search(AP, s)
        if a: n = n.replace("'", a.group(0))
        bare = re.sub('[ ·-]', '', n)
        if bare == k.replace('-', '') and len(bare) == len(s):  # glued words, only separators were added: keep the case of every letter
            c = iter(s); n = ''.join(x if x in ' ·-' else (x.upper() if next(c).isupper() else x) for x in n); out += [t[at:m.start()], n]; at = m.end(); continue
        n = n.upper() if s.isupper() and len(s) > 1 and not a else n[0].upper() + n[1:] if s[0].isupper() else n
        out += [t[at:m.start()], n]; at = m.end()
    return ''.join(out) + t[at:]
def fix(t, ru, M, f):
    out = []
    for i, x in enumerate(TAG.split(t)):
        if i % 2 == 0 and x: x = words_fix(rules(x, ru, f != 'description'), M); x = words_fix(rules(x, ru, f != 'description'), M)  # a corrected word may complete a phrase
        out.append(x)
    return ''.join(out)
def card(a):
    p, j, r, M = a; rt = None; out = []
    for f in F:
        o = j[f] or ''
        if not o: continue
        if rt is None: rt = ' '.join(plain(r.get(x)) for x in F)
        n = fix(o, rt, M, f)
        if f != 'description' and len(n) > 255: n = re.sub(r'[\s,;:(/&-]+\S*$', '', n[:256])  # the column holds 255 characters: drop the last, cut word
        if n != o: out.append([p, f, o, n])
    return out
def main():
    site, dump = sys.argv[1:3]; M = {} if '--rules-only' in sys.argv else json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/desc_words_map.json'))
    ru = {}; uk = {}
    for l in open(dump, encoding='utf8'):
        j = json.loads(l); (ru if int(j['language_id']) == 2 else uk)[int(j['product_id'])] = j
    with mp.Pool(6) as pool: P = [x for c in pool.imap(card, ((p, j, ru.get(p, {}), M) for p, j in uk.items()), 400) for x in c]
    json.dump(P, open(D + f'plan_{site}.json', 'w'), ensure_ascii=False)
    print(site, 'plan', len(P), dict(collections.Counter(x[1] for x in P)), 'cards', len({x[0] for x in P}), 'shortened to 255:', dict(collections.Counter(x[1] for x in P if x[1] != 'description' and len(x[2]) > 240 and len(x[3]) < len(x[2]) - 3)))
if __name__ == '__main__': main()
