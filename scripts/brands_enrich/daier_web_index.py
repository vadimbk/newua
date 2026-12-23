#!/usr/bin/env python3
"""Load chinadaier.com wp-json posts and report which card model codes appear where."""
import json, glob, re, html

B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222'

def posts():
    for f in glob.glob(B + '/src/chinadaier.com/wpjson/wp-json*.html'):
        for p in json.load(open(f)):
            c = p['content']['rendered']
            t = re.sub(r'<(br|/p|/tr|/li|/h\d|/div)[^>]*>', '\n', c)
            t = re.sub(r'</t[dh]>', ' | ', t)
            t = re.sub(r'\[/?vc_[^\]]*\]', '\n', html.unescape(re.sub(r'<[^>]+>', '', t)))
            yield {'url': p['link'], 'title': html.unescape(p['title']['rendered']), 'text': t, 'html': c, 'raw': f.replace(B + '/', '')}

def code(name):
    # model code: first latin token with a digit or a dash
    for tok in re.findall(r'[A-Za-z][A-Za-z0-9./+-]*[A-Za-z0-9]', name.replace('Daier', ' ')):
        if re.search(r'\d|-', tok) and not re.match(r'(ON|OFF|DC|AC|SMD|pin)\b', tok) and '-OFF' not in tok:
            return tok
    return ''

def find_re(c):
    parts = [re.escape(x) for x in re.split(r'[-\s]', c) if x]
    return re.compile(r'(?<![A-Za-z0-9])' + r'[-\s]?'.join(parts) + r'(?![A-Za-z0-9])', re.I)

if __name__ == '__main__':
    ps = list(posts())
    print(len(ps))
    cards = json.load(open(B + '/rest_Daier.json'))['Daier']
    codes = {}
    for c in cards:
        codes.setdefault(code(c[3]), []).append(c)
    for k, cs in sorted(codes.items()):
        if not k:
            print('NOCODE', [(c[0], c[3]) for c in cs]); continue
        r = find_re(k)
        tit = [p for p in ps if r.search(p['title'])]
        body = [p for p in ps if p not in tit and r.search(p['text'])]
        loose = []
        if not tit and not body:
            r2 = re.compile(re.escape(k), re.I)
            loose = [p for p in ps if r2.search(p['title'] + p['text'])]
        u = lambda l: ' '.join(p['url'].split('.com/')[1].strip('/') for p in l[:4])
        print(k, len(cs), 'T%d[%s] B%d[%s] L%d[%s]' % (len(tit), u(tit), len(body), u(body), len(loose), u(loose)))
