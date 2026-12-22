#!/usr/bin/env python3
"""Match GI cards (dump) to grandinstrument.ua product slugs from the sitemap.
usage: match.py <dump.json[,dump_new.json]> <urls_all.txt> <out.json>
Exact key first (lowercase, Cyrillic look-alikes folded, non-alnum dropped), then transliteration variants of Cyrillic articles."""
import json, re, sys, itertools, collections

LOOK = str.maketrans('асеокрхувтнмз', 'aceokpxyvthm3')
TR = {'а': ['a'], 'б': ['b'], 'в': ['v', 'w'], 'г': ['g', 'h'], 'ґ': ['g'], 'д': ['d'], 'е': ['e'], 'є': ['e', 'ye', 'je'],
      'ё': ['e', 'yo'], 'ж': ['zh', 'j'], 'з': ['z'], 'и': ['i', 'y'], 'і': ['i'], 'ї': ['i', 'yi'], 'й': ['y', 'j', 'i'],
      'к': ['k'], 'л': ['l'], 'м': ['m'], 'н': ['n'], 'о': ['o'], 'п': ['p'], 'р': ['r'], 'с': ['s'], 'т': ['t'],
      'у': ['u'], 'ф': ['f'], 'х': ['h', 'kh', 'x'], 'ц': ['c', 'ts'], 'ч': ['ch'], 'ш': ['sh'], 'щ': ['sch', 'shch'],
      'ъ': [''], 'ы': ['y', 'i'], 'ь': [''], 'э': ['e'], 'ю': ['yu', 'ju', 'u'], 'я': ['ya', 'ja']}


def key(s):
    return re.sub(r'[^a-z0-9]', '', s.lower().translate(LOOK))


def translit_keys(s, cap=4096):
    s = re.sub(r'[^0-9a-zа-яёіїєґ]', '', s.lower())
    parts = [TR.get(ch, [ch]) for ch in s]
    out = set()
    for combo in itertools.product(*parts):
        out.add(''.join(combo))
        if len(out) >= cap:
            break
    return out


def main(dump, urls, outp):
    d = {}
    for x in dump.split(','):
        d.update(json.load(open(x)))
    slugs = [u.rstrip('/').split('/')[-1] for u in open(urls).read().split() if '/ua/' in u]
    idx = collections.defaultdict(list)
    for s in slugs:
        idx[key(s)].append(s)
    res, miss = {}, []
    for pid, c in d.items():
        codes = [re.sub(r'^1?GI-', '', x.strip(), flags=re.I) for x in c['upc'].split(',') if re.match(r'^1?GI-', x.strip(), re.I)]
        got = None
        for a in codes:
            if key(a) in idx:
                got = (a, idx[key(a)], 'exact'); break
        if not got:
            for a in codes:
                hits = sorted({s for k in translit_keys(a) for s in idx.get(k, [])})
                if hits:
                    got = (a, hits, 'translit'); break
        if got:
            res[pid] = {'code': got[0], 'codes': codes, 'slugs': got[1], 'how': got[2]}
        else:
            miss.append({'pid': pid, 'upc': c['upc'], 'status': c['status'], 'brand': c['brand'], 'name': c['name'].get('2', '')})
    json.dump({'hit': res, 'miss': miss}, open(outp, 'w'), ensure_ascii=False, indent=0)
    print('cards', len(d), 'hit', len(res), 'translit', sum(1 for v in res.values() if v['how'] == 'translit'),
          'multi', sum(1 for v in res.values() if len(v['slugs']) > 1), 'miss', len(miss))


if __name__ == '__main__':
    main(*sys.argv[1:4])
