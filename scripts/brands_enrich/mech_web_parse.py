"""Parse cached Mechanic pages of all sources into one index (src/mech_web_index.json)."""
import json, re, html, glob
BASE = '/var/www/ls.radio-shop.com.ua/save/brands_20261222'
S = BASE + '/src/'

def clean(t):
    t = re.sub(r'(?s)<!--.*?-->', '', t)
    return re.sub(r'(?s)<(script|style)\b.*?</\1>', '', t)

def text(t):
    b = re.sub(r'<br[^>]*>|</(p|li|tr|div|h\d)>', '\n', t)
    b = html.unescape(re.sub(r'<[^>]+>', ' ', b)).replace('\xa0', ' ')
    b = re.sub(r'[ \t\r]+', ' ', b)
    return re.sub(r'\n\s*\n+', '\n', b).strip()

def rows(t):
    out = []
    for tr in re.findall(r'(?s)<tr\b.*?</tr>', t):
        c = [text(x).replace('\n', ' ').strip() for x in re.findall(r'(?s)<t[dh]\b[^>]*>(.*?)</t[dh]>', tr)]
        if len(c) >= 2 and any(c):
            out.append([c[0], ' | '.join(c[1:])])
    return out

def ld(t):
    for m in re.findall(r'(?s)<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t):
        try:
            d = json.loads(m, strict=False)
        except Exception:
            continue
        for x in (d if isinstance(d, list) else d.get('@graph', [d])):
            if isinstance(x, dict) and x.get('@type') == 'Product':
                return x
    return {}

idx = []
def add(url, src, path, name, specs, features, images, **kw):
    idx.append(dict(url=url, src=src, raw=path.replace('/var/www/ls.radio-shop.com.ua/', ''), name=name,
                    specs=specs, features=features[:3000], images=list(dict.fromkeys(images)), **kw))

# maker site
for url, p in json.load(open(S + 'mech_web_hk_pages.json')).items():
    if '/goods/detail/' not in url:
        continue
    raw = open(p, errors='replace').read()
    t = clean(raw)
    a = t.find('Prev_Product')
    head = text(t[:a if a > 0 else len(t)])
    m = list(re.finditer(r'(?m)^ ?(.*)\n ?Model[：:] ?(.*)$', head))
    name, model, short = '', '', ''
    if m:
        name, model = m[-1].group(1).strip(), m[-1].group(2).strip()
        short = head[m[-1].end():].replace('Back', '').strip()
    b = t.find('Product_detail')
    e = t.find('Relate_Product')
    det = t[b:e] if b > 0 and e > b else ''
    g = t.find('Prd_imgte')
    gallery = re.findall(r'src="(/data/attached/goods/[^"]+_800x800\.\w+)"', t[g:b if b > g else len(t)])
    imgs = gallery + re.findall(r'src="(/data/attached/image/[^"]+)"', det)
    add(url, 'mechanic.hk', p, f'{name} {model}'.strip(), rows(det), (short + '\n' + text(det).replace('Product_detail', '')).strip(),
        ['https://mechanic.hk' + x for x in imgs], model=model)

pages = json.load(open(S + 'mech_web_pages.json'))
for url, p in pages.items():
    raw = open(p, errors='replace').read()
    j = ld(raw)
    t = clean(raw)
    h1 = re.search(r'(?s)<h1[^>]*>(.*?)</h1>', t)
    name = j.get('name') or (text(h1.group(1)) if h1 else '')
    im = j.get('image') or []
    im = [im] if isinstance(im, str) else [x if isinstance(x, str) else x.get('url', '') for x in im]
    desc = text(html.unescape(str(j.get('description', ''))))
    src = url.split('/')[2].replace('www.', '')
    specs = rows(t)
    ean = str(j.get('gtin13') or j.get('gtin') or '')
    mpn = str(j.get('mpn') or '')
    if src == 'akinfotools.com':
        m = re.search(r'(?s)class="tab-pane fade show active"[^>]*>(.*?)class="tab-pane fade"', t)
        if m:
            body = text(re.sub(r'(?s)<table.*?</table>', '', m.group(1)))
            desc = body or desc
        specs = [r for r in specs if r[1] and r[0] not in ('Name', 'Email', 'Mobile No.', '')]
    if src == 'gotronik.pl':
        m = re.search(r'(?s)itemprop="description"[^>]*>(.*?)</div>', t)
        if m and len(text(m.group(1))) > len(desc):
            desc = text(m.group(1))
        im = im or ['https://www.gotronik.pl/' + x.lstrip('/') for x in re.findall(r'href="((?:https://www\.gotronik\.pl/)?images/[^"]+\.(?:jpg|png|jpeg|webp))"', t, re.I)]
    add(url, src, p, name, specs, desc, im, ean=ean, mpn=mpn)

# maker product-solution site (mirror of mechanicgroup.cn)
for url, p in json.load(open(S + 'mech_web_wm_pages.json')).items():
    raw = open(p, errors='replace').read()
    t = clean(raw)
    a = t.find('Product Details')
    b = t.find('Product Description', a)
    if a < 0 or b < 0:
        continue
    e = t.find('Related Products', b)
    head = text(t[a:b]).split('\n')
    head = [x.strip() for x in head[1:] if x.strip() not in ('', '+')]
    if not head:
        continue
    body = '\n'.join(head)
    body = re.split(r'Key words:|Classification:|Telephone:', body)[0].strip()
    desc = text(t[b:e]).replace('Product Description', '').strip()
    gal = re.findall(r'lazy="(https://omo-oss-image[^"]+)"', t[:b])
    big = ['http://webshopmechanic.com/' + x for x in re.findall(r'<img[^>]+src="((?:jpg|png)/(?!s\.png)[^"]+)"', t[b:e])]
    add(url, 'webshopmechanic.com', p, head[0], rows(t[a:e]), (body + '\n' + desc).strip(), gal + big)

# gsm-forsage (UA dealer, EN store view)
for f in sorted(glob.glob(S + 'gsm-forsage.com/*.html')):
    raw = open(f, errors='replace').read()
    h = re.search(r'(?s)<span class="base"[^>]*itemprop="name">(.*?)</span>', raw)
    u = re.search(r'property="og:url" content="([^"]+)"', raw) or re.search(r'itemprop="url" content="([^"]+)"', raw)
    if not h or not u or 'itemprop="sku"' not in raw:
        continue
    t = clean(raw)
    d = re.search(r'(?s)<div class="product attribute description"[^>]*>(.*?)</div>\s*</div>', t)
    og = re.findall(r'property="og:image" content="([^"]+)"', raw)
    big = re.findall(r'"full":"([^"]+)"', raw)
    imgs = [x.replace('\\/', '/') for x in big] or og
    imgs = [re.sub(r'/cache/[0-9a-f]{32}/', '/', x) for x in imgs]
    add(u.group(1), 'gsm-forsage.com', f, text(h.group(1)), [r for r in rows(t) if r[0] != 'Product code'],
        text(d.group(1)) if d else '', imgs)

# single dealer pages found by search
import os
for site in ('wst.in.ua', 'all-spares.com', 'abest.in', 'vseplus.com', 'bigl.ua', 'radiostore.com.ua'):
    for f in sorted(glob.glob(S + site + '/*.html')):
        if '/search_' in f or 'repairing_mat' in f:
            continue
        raw = open(f, errors='replace').read()
        j = ld(raw)
        t = clean(raw)
        h = re.search(r'(?s)<h1[^>]*>(.*?)</h1>', t)
        u = re.search(r'property="og:url"[^>]*content="([^"]+)"', raw) or re.search(r'rel="canonical"[^>]*href="([^"]+)"', raw)
        if not h or not u:
            continue
        d = re.search(r'(?s)id="(?:tab-description|product_tabs_description)"[^>]*>(.*?)</div>\s*</div>', t)
        desc = text(html.unescape(str(j.get('description', '')))) if j else ''
        if d and len(text(d.group(1))) > len(desc):
            desc = text(d.group(1))
        im = j.get('image') or re.findall(r'property="og:image"[^>]*content="([^"]+)"', raw)
        im = [im] if isinstance(im, str) else [x if isinstance(x, str) else x.get('url', '') for x in im]
        add(u.group(1), site, f, text(h.group(1)), rows(t), desc, im)

# already downloaded diyfixtool catalogue
d = json.load(open(S + 'diyfixtool.json'))
for x in (d['products'] if isinstance(d, dict) else d):
    if 'mechanic' not in (x.get('title', '') + ' ' + x.get('vendor', '')).lower():
        continue
    add('https://www.diyfixtool.com/products/' + x['handle'], 'diyfixtool.com', S + 'diyfixtool.json', x['title'],
        rows(x.get('body_html') or ''), text(x.get('body_html') or ''), [i['src'] for i in x.get('images', [])],
        variants=[v['title'] for v in x.get('variants', [])])
json.dump(idx, open(S + 'mech_web_index.json', 'w'), ensure_ascii=False)
import collections
for s in collections.Counter(i['src'] for i in idx).items():
    g = [i for i in idx if i['src'] == s[0]]
    print(s, 'named', sum(bool(i['name']) for i in g), 'specs', sum(bool(i['specs']) for i in g), 'img', sum(bool(i['images']) for i in g))
