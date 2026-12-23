#!/usr/bin/env python3
"""Build facts/<Brand>_web.json from the raw pages saved in src/. Read-only for the shop."""
import glob, html, json, re, subprocess

ROOT = '/var/www/ls.radio-shop.com.ua/save/brands_20261222'
SRC = ROOT + '/src/'
CARDS = json.load(open(ROOT + '/rest_Small.json'))
NAMES = {r[0]: r[3] for rows in CARDS.values() for r in rows}
OUT = {b: {} for b in CARDS}


def one(pattern):
    f = sorted(glob.glob(SRC + pattern))
    assert f, pattern
    return f[0]


def read(f):
    return open(f, encoding='utf-8', errors='replace').read()


def lines(f):
    s = re.sub(r'(?is)<(script|style|noscript)\b.*?</\1>', ' ', read(f))
    s = re.sub(r'(?i)<(br|/p|/div|/li|/tr|/h\d|/td|/th)[^>]*>', '\n', s)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    return [x for x in (re.sub(r'\s+', ' ', l).strip() for l in t.split('\n')) if x]


def pdf(f, *args):
    return subprocess.run(['nice', 'pdftotext', '-layout', *args, f, '-'],
                          capture_output=True, text=True, timeout=60).stdout


def between(ls, start, ends, inc=False):
    """lines after the first one matching start, up to the first matching ends"""
    out, on = [], False
    for l in ls:
        if not on:
            on = bool(re.search(start, l))
            if on and inc:
                out.append(l)
            continue
        if re.search(ends, l):
            break
        out.append(l)
    return out


def add(brand, pid, url, src, raw, model, exact, why, specs=(), kit=(), features='',
        images=(), row='', ean='', mpn='', specs_text=''):
    r = {'name': NAMES[pid], 'url': url, 'src': src, 'raw': raw.replace(ROOT, 'save/brands_20261222'),
         'model_on_page': model, 'exact': exact, 'why': why, 'row': row,
         'specs': [list(x) for x in specs], 'kit': list(kit), 'features': features[:3000],
         'images': list(images), 'ean': ean, 'mpn': mpn}
    if specs_text:
        r['specs_text'] = specs_text[:12000]
    OUT[brand][pid] = r


# ---------------- JAKEMY (web.archive copies of jakemy.com) ----------------
CDX = json.load(open(SRC + 'webarchive/cdx_jakemy.json'))[1:]
ARCH = {o.split('/imageRepository/')[1]: t for o, t, s in CDX if '/imageRepository/' in o}


def wb_url(f):
    """original url and snapshot url of an archived file, resolved through the CDX index"""
    ts = re.search(r'web_(\d{14})id', f).group(1)
    rows = [o for o, t, s in CDX if t == ts]
    tail = re.sub(r'\.html$', '', f.split('jakemy.com_', 1)[1])
    norm = lambda u: re.sub(r'[^A-Za-z0-9]+', '', u.lower())
    best = [o for o in rows if norm(tail).replace('80', '', 1) in norm(o) or norm(o).endswith(norm(tail))]
    o = (best or rows)[0]
    return 'https://web.archive.org/web/%s/%s' % (ts, o)


def old_detail(pid, num, code, why_extra=''):
    f = one('webarchive/*products_detail_productId_%d.html' % num)
    ls = lines(f)
    body = between(ls, r'^Browse similar products|^Product profile', r'^Products in detail')
    keys = {'Product number:': 'Product number', 'The quantity of the product:': 'The quantity of the product',
            'Product of magnetic:': 'Product of magnetic', 'Product material:': 'Product material',
            'Shelf time:': 'Shelf time'}
    specs, title, profile = [], '', ''
    for i, l in enumerate(ls):
        if l in keys and i + 1 < len(ls):
            specs.append([keys[l], ls[i + 1]])
        if l == 'Product name:' and not title:
            title = ls[i + 1]
        if l.startswith('Product profile:') and not profile:
            profile = l.split(':', 1)[1].strip()
    imgs = re.findall(r'/imageRepository/([0-9a-f-]{36}\.jpg)', read(f))
    imgs = [x for x in dict.fromkeys(imgs) if not x.startswith('c8277ef0')]
    urls = ['https://web.archive.org/web/%sim_/http://www.jakemy.com/imageRepository/%s'
            % (ARCH.get(x, re.search(r'web_(\d{14})id', f).group(1)), x) for x in imgs]
    missing = sum(1 for x in imgs if x not in ARCH)
    url = 'https://web.archive.org/web/%s/http://www.jakemy.com/products_detail/productId=%d.html' % (
        re.search(r'web_(\d{14})id', f).group(1), num)
    add('JAKEMY', pid, url, 'web.archive.org (jakemy.com, old site 2017)', f, code, True,
        'maker page titled "%s"%s; images are every content picture of the page, not checked visually%s'
        % (title, why_extra, ', %d of them have no archived copy in the index' % missing if missing else ''),
        specs=specs, features=(title + '\n' + profile).strip(), images=urls, mpn=code)


def new_wp(pid, ts, code, img_re, why):
    f = one('webarchive/*%sid__https_www.jakemy.com_product_jm-*' % ts)
    ls = lines(f)
    i = next(n for n, l in enumerate(ls) if l == 'Description')
    body = []
    for l in ls[i:]:
        if l.startswith('*All pictures') or l.startswith('Contact Us'):
            break
        if l != 'Description':
            body.append(l)
    sp = next((n for n, l in enumerate(body) if re.match(r'Specification\s*[:\uff1a]', l)), len(body))
    ac = next((n for n, l in enumerate(body) if re.match(r'Accessories\s*[:\uff1a]', l)), None)
    specs, tail = [], body[sp + 1:]
    labels = ['Model number', 'Color', 'Size', 'Bits material', 'Single gross weight', 'Certificate',
              'MOQ', 'Service', 'Package type']
    for n, l in enumerate(tail):
        if l in labels:
            v = []
            for x in tail[n + 1:]:
                if x in labels:
                    break
                v.append(x)
            specs.append([l, '; '.join(v)])
    kit = body[ac + 1:sp] if ac is not None else []
    slug = re.search(r'product_(jm-[a-z0-9]+)', f).group(1)
    imgs = []
    for u in re.findall(r'https://www\.jakemy\.com/wp-content/uploads/[^"\' \\<>]+?\.jpg', read(f)):
        if re.search(img_re, u.rsplit('/', 1)[1]) and not re.search(r'-\d+x\d+\.jpg$', u):
            imgs.append('https://web.archive.org/web/%sim_/%s' % (ts, u))
    add('JAKEMY', pid, 'https://web.archive.org/web/%s/https://www.jakemy.com/product/%s/' % (ts, slug),
        'web.archive.org (jakemy.com)', f, code, True, why, specs=specs, kit=kit,
        features='\n'.join(body[:ac if ac is not None else sp]), images=dict.fromkeys(imgs), mpn=code)


old_detail('898041', 161, 'JM-OP13', '; name on page "ESD Spudger", material CR-V')
old_detail('898048', 153, 'JM-Z15', '; "PCB Stand Series" = our multi-purpose board holder')
old_detail('898042', 197, 'JM-Z12', '; "Memory Metal Scraping Knife"')
new_wp('898032', '20211016081135', 'JM-P01', r'P01',
       'maker page of JM-P01, 74 in 1. DOUBT: our name says 70 pieces; the page and its picture names (JM-P01S) say 74 in 1')
old_detail('898040', 160, 'JM-OP07', '; 3 IN 1 = our "3 pieces"')
old_detail('898093', 33, 'JM-6091', '; 37 IN 1 as ours')
new_wp('898094', '20200813172326', 'JM-6092A', r'\u5934\u50cf', 'maker page JM-6092A, 57 in 1 as ours; pictures on the page have generic file names, check visually')
old_detail('898038', 169, 'JM-OP16', '; 6 IN 1 as ours, PP plastic')
old_detail('898039', 166, 'JM-OP11', '; 10 IN 1 as ours')
new_wp('898089', '20201022210508', 'JM-8117', r'8117', 'maker page JM-8117, 37 in 1. DOUBT: our name says 36 in 1')
new_wp('898091', '20220118045103', 'JM-8127', r'8127', 'maker page JM-8127, 53 in 1 as ours')
new_wp('898090', '20220520114208', 'JM-8132', r'8132', 'maker page JM-8132, 45 in 1 as ours')
old_detail('898058', 182, 'JM-T10-11', '; "Replaceable Anti-static Tweezers Set" as ours')
# 6098: the 2019 site page
f = one('webarchive/*jm-6098_p51.html')
ls = lines(f)
body = between(ls, r'^Product Details', r'^Hot Tags', inc=False)
kit = body[body.index('Accessories:') + 1:] if 'Accessories:' in body else []
imgs = ['https://web.archive.org/web/20190717004443im_/https://www.jakemy.com' + u for u in
        dict.fromkeys(re.findall(r'/uploadfile/\d+/\d+/[a-f0-9]+_medium\.jpg', read(f)))]
add('JAKEMY', '898095', 'https://web.archive.org/web/20190717004443/https://www.jakemy.com/small-professional-diy-screwdriver-set-jm-6098_p51.html',
    'web.archive.org (jakemy.com)', f, 'JM-6098', True, 'maker page JM-6098, 66 IN 1 as ours',
    features='\n'.join(body), kit=kit, images=imgs + ['https://web.archive.org/web/20190717004443im_/https://www.jakemy.com/js/htmledit/kindeditor/attached/20190426/' + x for x in
            re.findall(r'attached/20190426/([0-9_]+\.jpg)', read(f))], mpn='JM-6098')

# ---------------- Amass ----------------
import sys
sys.path.insert(0, '/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from small_web_tme import table
head, units, tab = table()
TME = 'https://www.tme.eu/html/EN/ramka_20760_EN_pelny.html'
tme_f = one('amass_dealers/*ramka*')


def tme_specs(sym):
    return [[head[i] + (' ' + units[i] if i < len(units) and units[i] else ''), tab[sym][i]]
            for i in range(len(head)) if tab[sym][i] not in ('', '-')]


def lcsc_imgs(n):
    s = read(one('lcsc/*C%d.html' % n))
    d = json.loads(re.findall(r'(?s)<script type="application/ld\+json"[^>]*>(.*?)</script>', s)[0])
    return d['image']


for pid, sym in (('7798599', 'EC3-F'), ('7798600', 'EC3-M'), ('7798601', 'EC5-F'), ('7798602', 'EC5-M')):
    imgs, extra = [], ''
    if sym.startswith('EC5'):
        n = 99882 if sym == 'EC5-F' else 99883
        imgs = lcsc_imgs(n)
        extra = '; photos from https://www.lcsc.com/product-detail/C%d.html (Changzhou Amass Elec %s)' % (n, sym)
    add('Amass', pid, TME, 'tme.eu (Amass comparison table)', tme_f, sym, True,
        'row %s, manufacturer AMASS, colour blue as ours%s' % (sym, extra), specs=tme_specs(sym), row=sym,
        images=imgs, mpn=sym)
ick = one('amass_dealers/*ickey*.pdf')
rot = read(one('amass_dealers/*rotorama.com_product_amass-xt60ne-f.html'))
add('Amass', '7806927', 'https://www.ickey.cn/static-pf/datasheet/cd/08/0625/cd080625f077385e0d19e6c806585c0f.pdf',
    'ickey.cn (Amass product specification PDF)', ick, 'XT60NE-F.G', True,
    'maker spec sheet XT60NE-F.G.* (B black, Y yellow; ours yellow). DOUBT: our name says 60 A, the sheet says rated 20 A on 16 AWG, 40-45 A rise table for 12 AWG',
    specs=[['耐电压', 'DC 500V'], ['额定电流', '20A 16#'], ['接触电阻', '0.60mΩ'], ['绝缘电阻', '2000MΩ'],
           ['瞬时电流', '40A 16#'], ['温升', '20A 4h <60℃ 16#'], ['爬电距离', '2.90mm'], ['插拔寿命', '100 times'],
           ['防护等级', 'IP40'], ['使用温度', '-20℃ to 120℃'], ['金属件', 'H59-1, 镀厚金 (Au) 0.03μm'],
           ['塑壳', 'PA66, B=黑色, Y=黄色, UL94-V0'], ['12# 温升 60℃/85℃', '40A / 45A'],
           ['14# 温升 60℃/85℃', '30A / 35A'], ['16# 温升 60℃/85℃', '25A / 30A']],
    specs_text=pdf(ick), mpn='XT60NE-F',
    images=list(dict.fromkeys(u for u in re.findall(r'https://[^"\' )]+/assets/images/[^"\' )]*xt60ne[^"\' )]*\.(?:jpg|png|webp)', rot))))
man = one('amass_dealers/*xt60e-f-manual-en.pdf')
add('Amass', '7798588', TME, 'tme.eu (Amass comparison table) + rotorama.com manual', tme_f, 'XT60E-F', True,
    'row XT60E-F, female panel socket, yellow, AMASS; extra text from the dealer manual %s' % man.replace(ROOT, 'save/brands_20261222'),
    specs=tme_specs('XT60E-F'), row='XT60E-F', features=pdf(man), mpn='XT60E-F')
for pid, syms in (('7798593', ['AM1015-F']), ('7798594', ['AM1015-M']), ('7799708', ['AM1015-F', 'AM1015-M'])):
    add('Amass', pid, TME, 'tme.eu (Amass comparison table)', tme_f, ' / '.join(syms), False,
        'Amass code AM1015 (series AM-1015); neither this table nor our name ties the code to "T-Plug" (only the earlier catalogue note calls AM-1015 a T plug): probable counterpart, not confirmed',
        specs=tme_specs(syms[0]), row=' + '.join(syms))

# ---------------- Habotest ----------------
PE = 'https://prime-electronics.eu/products/'


def prime(pid, handle, code, why_extra='', exact=True):
    f = next(x for x in sorted(glob.glob(SRC + 'habotest/prime*_products_*.json')) if json.load(open(x))['product']['handle'] == handle)
    p = json.load(open(f))['product']
    body = p['body_html'] or ''
    specs = []
    for tr in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>', body):
        c = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()
             for x in re.findall(r'(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>', tr)]
        if len(c) >= 2 and any(c):
            specs.append([c[0], ' | '.join(c[1:])])
    t = re.sub(r'(?is)<table.*?</table>', ' ', body)
    t = re.sub(r'(?i)<(br|/p|/li|/h\d|/div)[^>]*>', '\n', t)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    t = '\n'.join(x for x in (re.sub(r'\s+', ' ', l).strip() for l in t.split('\n')) if x)
    add('Habotest', pid, PE + handle, 'prime-electronics.eu (dealer)', f, code, exact,
        'dealer product "%s"%s' % (p['title'], why_extra), specs=specs, features=t,
        images=[i['src'] for i in p['images']])


prime('7793967', 'habotest-ht89-non-contact-voltage-tester-diode-tester-2', 'HT89')
prime('7793951', 'digital-universal-multimeter-habotest-ht112a-true-rms-1', 'HT112A')
prime('7793952', 'true-rms-digital-universal-multimeter-habotest-ht112b-2', 'HT112B',
      '; EAN 05907489606677 is from the mts.ee listing seen in search results only, not saved')
prime('7793953', 'digital-multimeter-with-flashlight-habotest-ht118a-true-rms-ncv-2', 'HT118A',
      '; table may hold sibling columns, take the HT118A column')
prime('7793955', 'habotest-ht118e-universal-digital-multimeter-true-rms-ncv', 'HT118E')
prime('7793956', 'digital-clamp-meter-habotest-ht208d', 'HT208D',
      '; table columns are "HT208A | HT208D": take the second value of each row')
for pid, pat, code, extra in (
        ('7793975', '*DOC034631690.pdf', 'HT107', 'maker manual (Russian translation, chipdip.ru) "Профессиональный тестер розеток HT107"; our "power meter HT-107 for sockets" is a socket tester'),
        ('7793949', '*DOC034544766.pdf', 'HT128', 'maker manual (Russian translation, chipdip.ru) for HT128')):
    f = one('habotest/' + pat)
    num = re.search(r'(\d{3})_(DOC\d+)', f)
    t = pdf(f)
    kit = []
    m = re.search(r'Комплект поставки:\s*([^\n]+)', t)
    if m:
        kit = [x.strip() for x in m.group(1).split(',')]
    add('Habotest', pid, 'https://static.chipdip.ru/lib/%s/%s.pdf' % num.groups(), 'chipdip.ru (manual PDF)', f, code,
        True, extra + '; two-column layout, read specs_text', specs_text=t, kit=kit)
for pid, code in (('7793954', 'HT118D'), ('7793948', 'HT123')):
    f = one('habotest/ek.ua_ua_%s*' % ('HABOTEST-' + code))
    ls = lines(f)
    i = next(n for n, l in enumerate(ls) if l == 'Характеристики ' + code)
    block = []
    for l in ls[i + 1:i + 120]:
        if re.match(r'(Відгуки|Обговорення|Поскаржитись|Інформація|Дивіться|Порівняти|Особливості|Повідомити|Додати)', l):
            break
        block.append(l)
    imgs = [u for u in dict.fromkeys(re.findall(r'https://[^"\' ]+/jpg_zoom1/\d+\.jpg', read(f)))]
    add('Habotest', pid, 'https://ek.ua/ua/HABOTEST-%s.htm' % code, 'ek.ua (price catalogue, not maker/dealer)', f, code,
        True, 'catalogue card "Habotest %s"; aggregator data, weaker than a maker sheet; specs_text is label/value lines in Ukrainian' % code,
        specs_text='\n'.join(block), images=imgs[:10])
f = one('habotest/www.fruugo.my*')
ld = json.loads([x for x in re.findall(r'(?s)<script type="application/ld\+json"[^>]*>(.*?)</script>', read(f)) if 'Product' in x][0], strict=False)
pr = next(x for x in ld.get('@graph', [ld]) if x.get('@type') == 'Product')
m = re.search(r'"gtin\d*"\s*:\s*"(\d+)"|EAN:?\s*</?[^>]*>?\s*(\d{13})', read(f))
add('Habotest', '7793950', 'https://www.fruugo.my/habotest-ht129-intelligent-multimeter-smart-digital-multimeter-color-screen-handheld-digital-multimeter/p-342828754-751331176',
    'fruugo.my (marketplace seller)', f, 'HT129', True,
    'listing of HABOTEST HT129; marketplace seller text, not the maker. Listing EAN is not a maker code, do not use',
    specs_text=pr.get('description', ''), features=pr.get('description', ''), images=[pr['image']] if isinstance(pr['image'], str) else pr['image'])

# ---------------- OWON ----------------
cat_f = one('owon_web/*logicbus*.pdf')
CAT = 'https://www.logicbus.com.mx/imagenes/18/OWON-product-catalogue.pdf'
common = [['Display', '3.7" color TFT display (640 x 480 pixels)'], ['Channel', 'single'], ['Record Length', '6K points'],
          ['Interpolation', 'sin(x)/x'], ['Probe Attenuation Factor', '1X, 10X, 100X, 1000X'], ['Input Coupling', 'DC, AC, and GND'],
          ['Vertical Sensitivity', '5mV/div - 5V/div (at input)'], ['Vertical Resolution (A/D)', '8 bits'],
          ['Max Input Voltage', '400V (DC + AC peak, 1MΩ input impedance, probe attenuation 10 : 1), CAT II'],
          ['Trigger Mode', 'Auto, Normal, and Single'], ['Acquisition Mode', 'Sample, Peak Detect, and Average'],
          ['DC Gain Accuracy', '±3%'], ['Waveform Storage', '4 waveforms'], ['Communication Interface', 'USB'],
          ['Power Supply', '100V-240V AC, 50/60Hz'], ['Li-ion Battery', "7.4V, 6 hours' operation"],
          ['Dimensions (W x H x D)', '115 x 180 x 40 (mm)'], ['Multimeter Full Scale Reading', '3 3/4 digits (max 4000 count)']]
ctext = pdf(cat_f)
a = ctext.find('HDS Series 1-channel')
seg = ctext[a:a + 9000]
for pid, code, rows in (
        ('898298', 'HDS1021M-N', [['Bandwidth', '20MHz'], ['Sample Rate', '500MS/s'], ['Rise Time (at input, typical)', '≤ 17.5ns'],
                                  ['Horizontal Scale (s/div)', '5ns/div - 100s/div, step by 1 - 2.5 - 5'],
                                  ['Input Impedance', '1MΩ ± 2%, in parallel with 18pF ± 5pF'], ['Trigger Type', 'Edge, and Video']]),
        ('898299', 'HDS3101M-N', [['Bandwidth', '100MHz'], ['Sample Rate', '1GS/s'], ['Rise Time (at input, typical)', '≤ 3.5ns'],
                                  ['Horizontal Scale (s/div)', '5ns/div - 100s/div, step by 1 - 2 - 5'],
                                  ['Input Impedance', '1MΩ ± 2%, in parallel with 15pF ± 5pF'], ['Trigger Type', 'Edge, Video, and Alternate']])):
    imgs, extra = [], ''
    if code == 'HDS3101M-N':
        imgs = lcsc_imgs_3101 = json.loads(re.findall(r'(?s)<script type="application/ld\+json"[^>]*>(.*?)</script>', read(one('owon_web/lcsc*3101*')))[0])['image']
        extra = '; photos from https://www.lcsc.com/product-detail/Oscilloscope_Owon-HDS3101M-N_C22392746.html'
    add('OWON', pid, CAT, 'logicbus.com.mx (OWON product catalogue PDF)', cat_f, code, True,
        'own column in the OWON catalogue table "HDS Series 1-channel"' + extra, specs=rows + common, row=code,
        specs_text=seg, images=imgs, mpn=code)


def manual(pid, pat, url, src, code, why, start=None, size=12000, exact=True, images=(), specs=()):
    f = one(pat)
    t = pdf(f)
    if start:
        hits = [m.start() for m in re.finditer(start, t)]
        if hits:
            t = t[hits[-1]:]
    add('OWON', pid, url, src, f, code, exact, why, specs_text=t[:size], images=images, specs=specs)


manual('898297', 'owon_web/*batronix*.pdf', 'https://www.batronix.com/files/Owon/HDS/HDS_Series_USER_MANUAL.pdf',
       'batronix.com (OWON HDS-N user manual)', 'HDS1022M-I',
       'manual covers HDS1022M-N, HDS1022M-I, HDS2062M-N, HDS3102M-N, HDS4202M-N; take the HDS1022M-I rows/columns',
       start=r'(?m)^.{0,20}Specifications\b.*$\n(?=[\s\S]{0,1500}Sampl)')
manual('898307', 'owon_web/selectumllc*B41T*.pdf', 'https://selectumllc.com/attachments/owon/OWON_35_SeriesB41T_USER_MANUAL.pdf',
       'selectumllc.com (OWON 35 series manual)', 'B35(T)(+)',
       'manual "B35(T)(+)": "+" is the offline record option, T = true RMS (ours has no T)',
       start=r'(?i)technical specifications')
manual('898296', 'owon_web/*MSO_SERIES_SPECIFICATION.pdf', 'https://cdn.shopify.com/s/files/1/0527/2692/3444/files/MSO_SERIES_SPECIFICATION.pdf',
       'cdn.shopify.com (OWON MSO series specification)', 'MSO7102TD', 'MSO7102TD is named in the specification; multi-model table, take its column')
manual('898311', 'owon_web/vikiwat*.pdf', 'https://vikiwat.com/userfiles/productimages/146479/files/146479.pdf',
       'vikiwat.com (OW16B spec sheet)', 'OW16B', 'spec sheet for OW16B')
f = one('owon_web/toolboom.com_en_owon-t5100*')
ls = lines(f)
i = next(n for n, l in enumerate(ls) if l == 'Technical Specifications')
tb = []
for l in ls[i + 1:i + 60]:
    if re.match(r'(Delivery|Payment|Warranty|Reviews|You may|Similar|Package)', l):
        break
    tb.append(l)
d = between(ls, r'^Description$', r'^Technical Specifications$')
imgs = [u for u in dict.fromkeys(re.findall(r'https://[^"\' ]+/tb\.com/p/911463/[^"\' ?]+\.(?:webp|jpg)', read(f)))]
add('OWON', '902256', 'https://toolboom.com/en/owon-t5100-oscilloscope-probe-2-pack/', 'toolboom.com (dealer)', f, 'T5100',
    True, 'dealer page "OWON T5100 Oscilloscope Probe (2 Pack)", 100 MHz 600 V as ours. DOUBT: dealer sells a 2-pack, our card states no quantity',
    specs_text='\n'.join(tb), features='\n'.join(d), images=imgs)
f = one('owon_web/*sainsmart*')
p = json.load(open(f))['product']
add('OWON', '902260', 'https://www.sainsmart.com/products/owon-sds-battery', 'sainsmart.com (dealer, discontinued)', f, 'Owon SDS Battery',
    True, 'OWON battery for SDS scopes: SDS6062, SDS7102, SDS8102, SDS8202 only (not every SDS model)',
    specs=[['Type', 'Li-Polymer Battery'], ['Voltage / capacity', '7.4V, 8000mA'], ['Power backup', '4 hours'],
           ['Warranty', '1 year'], ['To be used with', 'SDS6062, SDS7102, SDS8102, SDS8202 (with or w/out VGA port)']],
    images=[i['src'] for i in p.get('images', [])])
f = one('owon_web/*markertek*')
add('OWON', '902259', 'https://www.markertek.com/product/lil-xds3104bat/owon-xds3104bat-battery-for-the-xds3000-e-series',
    'markertek.com (dealer)', f, 'XDS3104BAT', False,
    'battery for XDS3000-E series only; our card says "XDS series" without a model, not confirmed; page gives no capacity', mpn='XDS3104BAT')
f = one('owon_web/*analogtechnologies*.pdf')
for pid, code in (('902257', 'P4060'), ('902258', 'P4100')):
    add('OWON', pid, 'https://www.analogtechnologies.com/document/P4060_P4100_P4250.pdf', 'analogtechnologies.com (generic datasheet)', f,
        code, False, 'same probe code but a generic datasheet, no OWON mark: not the OWON accessory', specs_text=pdf(f))

# ---------------- Halnziye ----------------
f = one('halnziye_dealers/www.umart*65629*')
ls = lines(f)
desc = []
for n, l in enumerate(ls):
    if re.search(r'(?i)^(product )?(description|specifications?|features)\b', l):
        desc = ls[n:n + 50]
        break
imgs = list(dict.fromkeys(u for u in re.findall(r'https://[^"\' ]+65629[^"\' ]*\.(?:jpg|png|webp)', read(f))))
add('Halnziye', '898187', 'https://www.umart.com.au/product/halnziye-hy880-nano-grey-thermal-grease-syringe-1g-65629',
    'umart.com.au (dealer)', f, 'HY880 1g', True,
    'dealer title "Halnziye HY880 Nano Grey Thermal Grease Syringe 1g" = our 1 g syringe; technical values: use the maker HY880 page already in facts/Halnziye.json',
    specs_text='\n'.join(desc), images=imgs)

# ---------------- HAKKO ----------------
f = one('hakko/*1509048.pdf')
ht = pdf(f)
for pid, code in (('7794270', 'B'), ('7794269', 'I'), ('7798803', 'SI'), ('7798921', 'SK'), ('7798920', 'K'),
                  ('7794272', '1.6D'), ('7798919', '2C'), ('7794271', '3.2D')):
    on = bool(re.search(r'900M-T-%s\b' % re.escape(code), ht))
    add('HAKKO', pid, 'https://www.farnell.com/datasheets/1509048.pdf', 'farnell.com (HAKKO tip catalogue)', f,
        '900M-T-%s' % code if on else '', False,
        ('HAKKO original is 900M-T-%s%s; our card is "900M-%s", nickel plated generic replacement (our text lists many compatible brands), originality not shown: do not take HAKKO data'
         % (code, '' if on else ' (not found in this catalogue)', code)))

# ---------------- EXtools ----------------
# nothing: no brand page and no datasheet of an EXtools model

# ---------------- Digital Tech ----------------


def dt(pid, pat, url, src, code, why, exact=True):
    f = one(pat)
    t = pdf(f)
    specs = []
    for l in t.split('\n'):
        c = [x for x in re.split(r'\s{3,}', l.strip()) if x]
        if len(c) == 2:
            specs.append(c)
    add('Digital Tech', pid, url, src, f, code, exact, why, specs=specs[:120], specs_text=t)


dt('193', 'dt_manuals/www.mantech*DT9205A*.pdf', 'https://www.mantech.co.za/datasheets/products/DT9205A-190514A.pdf',
   'mantech.co.za (datasheet)', 'DT9205A', 'datasheet of model DT9205A; generic design sold under many labels, not a Digital Tech document')
dt('876901', 'dt_manuals/*DT182.pdf', 'https://www.rcscomponents.kiev.ua/datasheets/DT182.pdf', 'rcscomponents.kiev.ua (datasheet)',
   'DT 182', 'datasheet of model DT 182; generic label')
dt('876910', 'dt_manuals/*DT700C.PDF', 'https://www.rcscomponents.kiev.ua/datasheets/DT700C.PDF', 'rcscomponents.kiev.ua (datasheet)',
   'DT700C', 'datasheet of model DT700C (two-column layout); generic label')
dt('194', 'dt_manuals/*Mextech_dt266*.pdf', 'https://insuzo.com/storage/industry/1740204777-Mextech%20dt266%20GI.pdf',
   'insuzo.com (Mextech DT266 sheet)', 'DT266', 'sheet of model DT266 by another label (Mextech)')
dt('195', 'dt_manuals/*DOC045817847.pdf', 'https://static.chipdip.ru/lib/817/DOC045817847.pdf', 'chipdip.ru (EKF 266/266F manual)',
   '266F', 'code is EKF "266F", not "DT-266F": sibling label, not confirmed', exact=False)
dt('897599', 'dt_manuals/*DOC045708524.pdf', 'https://static.chipdip.ru/lib/708/DOC045708524.pdf', 'chipdip.ru (EKF manual)',
   'МAS830L', 'manual of model MAS830L (EKF label) covering MAS830B/MAS830L/MAS838: take MAS830L columns')
f = one('dt_manuals/cnzengo*')
ls = lines(f)
tb = between(ls, r'^Model$', r'^(Detailed|Contact|Send|Packaging)', inc=True)
for pid, code in (('876905', 'DT33B'), ('876906', 'DT33C'), ('876907', 'DT33D')):
    add('Digital Tech', pid, 'https://cnzengo.en.made-in-china.com/product/yQJYXHSxsmcV/China-Digital-Multimeter-Dt33-with-Digital-LCD-Palm-Dt33-Series-Multimeter.html',
        'made-in-china.com (another maker, DT33 series)', f, code, False,
        'family page of another maker (DT33B/C/D), not a datasheet of our item; owner of the task to decide', specs_text='\n'.join(tb[:40]))

OUT['OWON']['902256']['images'] = [u for u in OUT['OWON']['902256']['images'] if '/1420x799/' in u or re.search(r'/480/.*-\d\.jpg$', u)]
for p in ('7793954', '7793948'):
    OUT['Habotest'][p]['images'] = [u for u in OUT['Habotest'][p]['images'] if u.startswith('https://ek.ua/')]
hal = OUT['Halnziye']['898187']
t = hal['specs_text'].split('\n')
if 'SPECIFICATIONS:' in t:
    seg = t[t.index('SPECIFICATIONS:') + 1:]
    seg = seg[:seg.index('Specifications')]
    hal['specs'] = [[seg[i], seg[i + 1]] for i in range(0, len(seg) - 1, 2)]
    hal['features'] = '\n'.join(t[3:t.index('SPECIFICATIONS:')])
from small_web_imgcheck import alive
# archived pictures whose file name carries the model code (found in the CDX index)
for pid, pat in (('898041', r'/op13-E'), ('898032', r'/JM-P01(S-|%20|-02)'), ('898039', r'/OP11\('), ('898091', r'/JM-8127-A-\d\.jpg')):
    extra = ['https://web.archive.org/web/%sim_/%s' % (t, o) for o, t, st in CDX
             if re.search(pat, o) and not re.search(r'-\d+x\d+\.', o)]
    OUT['JAKEMY'][pid]['images'] = list(dict.fromkeys(OUT['JAKEMY'][pid]['images'] + extra))
    OUT['JAKEMY'][pid]['why'] += '; some pictures found in the archive index by file name'
for data in OUT.values():
    for v in data.values():
        if v['images']:
            good = alive(v['images'])
            dead = len(v['images']) - len(good)
            v['images'] = good
            v['why'] = re.sub(r', \d+ of them have no archived copy in the index', '', v['why'])
            if dead:
                v['why'] += '; %d picture links did not answer and were dropped' % dead

for brand, data in OUT.items():
    path = '%s/facts/%s_web.json' % (ROOT, brand.replace(' ', '_'))
    json.dump(data, open(path, 'w'), ensure_ascii=False, indent=1)
    ex = sum(v['exact'] for v in data.values())
    print(brand, len(CARDS[brand]), 'exact', ex, 'not', len(data) - ex, 'none', len(CARDS[brand]) - len(data))
