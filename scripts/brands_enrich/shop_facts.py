#!/usr/bin/env python3
"""Turn verified Shopify matches (match/<Brand>_shop.tsv: pid, handle, variant substring, kit 0/1, note)
into facts/<Brand>_shop.json in the AGENT_BRIEF format."""
import json, re, sys, html
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
brand, src, base = sys.argv[1], sys.argv[2], sys.argv[3].rstrip('/')
P = {p['handle']: p for p in json.load(open(B + 'src/' + src + '.json'))}
names = {c[0]: c[3] for c in json.load(open(B + 'emt_brand_cards.json'))[brand]}

def text_lines(h):
    h = re.sub(r'(?i)<br\s*/?>|</(p|li|div|h\d|tr)>', '\n', h)
    h = re.sub(r'(?i)</t[dh]>', ' : ', h)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', h))
    out = []
    for l in t.split('\n'):
        l = re.sub(r'[ \t\u00a0]+', ' ', l).strip(' :')
        if l:
            out.append(l)
    return out

KIT = re.compile(r'(?i)^(package|packing|included|includes|in the box|what.?s in|this .*kit includes|kit includes|list)\b.*')
SPEC = re.compile(r'(?i)^(specification|specifications|parameters?|product parameters?|technical)')
out, bad = {}, []
for line in open(B + 'match/%s_shop.tsv' % brand):
    f = line.rstrip('\n').split('\t')
    pid, h, var, kit = f[0], f[1], f[2], f[3] == '1'
    p = P[h]
    vid = None
    if var:
        vs = [v for v in p['variants'] if var.lower() in v['title'].lower()]
        if not vs:
            bad.append((pid, var, [v['title'] for v in p['variants']]))
            continue
        vid = vs[0]['id']
    lines = text_lines(p['body_html'])
    specs, kits, mode = [], [], ''
    for l in lines:
        if KIT.match(l):
            mode = 'kit'
            rest = l.split(':', 1)[1].strip() if ':' in l else ''
            if rest:
                kits += [x.strip() for x in re.split(r'[;,]\s*(?=\d+\s*[x*×]|\d+\s*pcs)', rest) if x.strip()]
            continue
        if SPEC.match(l) and len(l) < 40:
            mode = 'spec'
            continue
        if mode == 'kit' and len(l) < 120:
            kits.append(l)
            continue
        m = re.match(r'^([^:]{2,45}?)\s*[:：]\s*(.{1,120})$', l)
        if m and not re.search(r'(?i)^(note|tips?|warning|features?)$', m.group(1)):
            specs.append([m.group(1).strip(), m.group(2).strip()])
            mode = 'spec'
        elif mode == 'spec' and len(l) > 120:
            mode = ''
    imgs = []
    for im in p['images']:
        if vid and im.get('variant_ids') and vid not in im['variant_ids']:
            continue
        imgs.append(im['src'].split('?')[0])
    out[pid] = {'name': names.get(pid, ''), 'url': base + '/products/' + h, 'src': src, 'raw': 'src/%s.json' % src,
                'model_on_page': p['title'], 'exact': True, 'why': 'verified by hand: ' + (f[4] if len(f) > 4 else ''),
                'row': var, 'specs': specs, 'kit': kits if kit else [], 'kit_page': kits,
                'features': '\n'.join(lines)[:6000], 'images': imgs, 'ean': '', 'mpn': ''}
json.dump(out, open(B + 'facts/%s_shop.json' % brand, 'w'), ensure_ascii=False, indent=1)
print(brand, len(out), 'bad variants', len(bad))
for b in bad: print(' ', b[0], b[1], b[2][:12])
