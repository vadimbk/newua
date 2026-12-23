#!/usr/bin/env python3
"""parse.py <work dir>: site/p/*.html -> maker.json {slug: {name, url, specs: [[name, value]], text, images}} (page body between the title and "Related Products")."""
import html, json, re, sys
W = sys.argv[1].rstrip('/') + '/'
cl = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
O = {}
for n in (1, 2, 3):
    for p in json.load(open(W + f'api/store_{n}.json')):
        h = open(W + 'site/p/' + p['slug'] + '.html').read(); nm = html.unescape(p['name'])
        h = re.sub(r'<(script|style|noscript|svg|header|footer)\b.*?</\1>|<!--.*?-->', ' ', h, flags=re.S)
        rows = []
        def tab(m):
            for tr in re.findall(r'<tr\b.*?</tr>', m.group(0), re.S):
                c = [x for x in (cl(x) for x in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', tr, re.S)) if x]
                if c and c not in rows: rows.append(c)
            return '\n'
        h = re.sub(r'<table\b.*?</table>', tab, h, flags=re.S)
        h = re.sub(r'</?(p|div|li|h\d|section|br|ul|span)\b[^>]*>', '\n', h)
        b = [x for x in (cl(x) for x in h.split('\n')) if x and x != '-->']
        j = next((k for k, x in enumerate(b) if x.startswith('Related Products')), len(b)); i = max([k for k, x in enumerate(b[:j]) if x == nm] or [0])
        i = min([k for k, x in enumerate(b[:j]) if x == nm] or [i])
        O[p['slug']] = {'name': nm, 'url': p['permalink'], 'specs': rows, 'text': list(dict.fromkeys(b[i:j])), 'images': [x['src'] for x in p['images']]}
json.dump(O, open(W + 'maker.json', 'w'), ensure_ascii=False, indent=1)
print(len(O), 'with specs', sum(bool(x['specs']) for x in O.values()), 'text chars', sum(len(' '.join(x['text'])) for x in O.values()))
