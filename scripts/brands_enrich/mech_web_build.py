"""Write facts/Mechanic_web.json and the summary from the hand-checked card -> page map."""
import json, re, html, collections
BASE = '/var/www/ls.radio-shop.com.ua/save/brands_20261222'
ROOT = '/var/www/ls.radio-shop.com.ua/'
IDX = json.load(open(BASE + '/src/mech_web_index.json'))
CARDS = {c[0]: c for c in json.load(open(BASE + '/rest_Mechanic.json'))['Mechanic']}

def mobilesentrix(slug):
    p = BASE + f'/src/mobilesentrix/p_{slug}.html'
    t = open(p, errors='replace').read()
    name = html.unescape(re.findall(r'class="copy-text">([^<]+)', t)[0]).strip()
    d = re.findall(r'property="og:description"\s+content="([^"]*)"', t)
    return dict(url=f'https://www.mobilesentrix.co.uk/{slug}', src='mobilesentrix.co.uk', raw=p.replace(ROOT, ''),
                name=name, specs=[], features=html.unescape(d[0]) if d else '',
                images=re.findall(r'property="og:image"\s+content="([^"]+)"', t)[:1])

def martview(slug):
    p = BASE + '/src/martview.com/' + slug
    t = open(p, errors='replace').read()
    b = re.sub(r'(?s)<(script|style)\b.*?</\1>', '', t)
    b = re.sub(r'\n\s*\n+', '\n', html.unescape(re.sub(r'<[^>]+>', '\n', b)))
    a = b.find('Features:', b.find('Product details'))
    return dict(url='https://www.martview.com/mechanic-v6-600w-2-in-1-vacuum-compress-integrated-machine.html', src='martview.com',
                raw=p.replace(ROOT, ''), name='Mechanic V6 600W 2-in-1 Vacuum & Compress Integrated Machine', specs=[],
                features=b[a:b.find('Customer reviews', a)].strip(),
                images=re.findall(r'property="og:image"[^>]*content="([^"]+)"', t))

def ref(r):
    if isinstance(r, int):
        return IDX[r]
    kind, key = r.split(':', 1)
    if kind == 'm':
        return mobilesentrix(key)
    if kind == 'v':
        import glob
        return martview(glob.glob(BASE + '/src/martview.com/mechanic_v6_600w*')[0].split('/')[-1])
    if kind == 'f':
        hit = [i for i in IDX if i['src'] == 'gsm-forsage.com' and ('cb-' + key) in i['url']]
    else:
        hit = [i for i in IDX if i['url'] == key]
    assert hit, r
    return hit[0]

# product_id -> (refs, exact, why, row); refs[0] is the primary page
M = {}
def add(pid, refs, why, row='', exact=True):
    assert pid not in M, pid
    M[pid] = (refs, exact, why, row)

# BGA balls XZ10 (leaded, 10000 pcs)
for pid, a, mm in (('7806505', 227, '0.25'), ('7806507', 223, '0.35'), ('7806506', 225, '0.3'), ('7806508', 224, '0.4'),
                   ('7806509', 226, '0.45'), ('7806510', 230, '0.5'), ('7806511', 251, '0.6')):
    add(pid, [a, 1861], f'XZ10 {mm}mm 10000 pcs: own dealer page plus the size row of the maker XZ10 page', f'{mm}mm (10,000 pieces per pack)')
add('7806512', [1861], 'maker XZ10 page lists 0.76mm (10,000 pieces per pack)', '0.76mm (10,000 pieces per pack)')

# power supplies, misc tools
add('7806420', [1325, 571, 78, 'f:00024251'], 'pages are DSP30D5; our name says DSP30DS (no page with that code, likely a typo in our name - not confirmed)', exact=False)
add('7811011', ['f:00026057'], 'MP-2405 24V/5A, full code in title')
add('7806410', [2123, 600, 'f:00024932'], 'A130 blower, code in title')
add('7810982', [749, 1957], 'FR2 double-sided blades, akinfo title says 100pcs; maker page: 5 pcs/box, 20 boxes (100)')

# T12 tips
add('7806473', [1385, 2129, 'f:00027655'], 'T12 OT-I', 'OT-I')
add('7806475', [1384, 2129, 'f:00027656'], 'T12 OT-IS', 'OT-IS')
add('7806477', [2129], 'maker OT tip page lists OT-TIS', 'OT-I/OT-SK/OT-IS/OT-TI/OT-TIS/OT-2.4D')
add('7806478', [1600, 2129], 'T12 OT-2.4D', 'OT-2.4D')

# 900M tips; series identified by our own product photos (Tcom/gal 13-0530..0534)
for pid, s in (('7806465', 'K'), ('7806466', 'I'), ('7806467', 'IS'), ('7806468', 'SK')):
    add(pid, [1907] + (['f:00015251'] if s == 'I' else []),
        f'High-quality = RD lead-free series (our photo 13-0533 shows the RD badge "High Quality"); maker RD Lead-Free page lists 900M-T-{s}', f'900M-T-{s}')
for pid, s in (('7806463', 'I'), ('7806464', 'IS')):
    add(pid, [1906, 2125], f'High-quality Gold matched to maker "RD Gold Plating" page (lists 900M-T-{s}); series link rests on the gold finish in our photo 13-0532 and on the I/IS-only range', f'900M-T-{s}')
for pid, s, gs in (('7806459', 'K', 1690), ('7806460', 'I', 1691), ('7806461', 'IS', 1692), ('7806462', 'SK', 1693)):
    add(pid, [gs, 1905], f'RD Series antistatic 900M-T-{s}', f'900M-T-{s}')
for pid, s, gs in (('7806469', 'I', 1469), ('7806470', 'IS', 1696), ('7806471', 'SK', 1697)):
    add(pid, [gs, 1904, 129], f'VS Series 900M-T-{s}', f'900M-T-{s}')
add('7806472', [129, 1904], 'VS Series pages list 900M-T-K', '900M-T-K')
add('7806452', [130], 'Super-fine Sensor Repair 900M-T-FS', '900M-T-FS')
add('7806453', [130, 1524], 'Super-fine Sensor Repair 900M-T-FI', '900M-T-FI')
for pid, s in (('7806454', 'K'), ('7806455', 'I'), ('7806456', 'IS'), ('7806457', 'SK'), ('7806458', 'CK')):
    add(pid, [1910] + ([1167] if s == 'CK' else []),
        f'maker pure copper tip page lists 900M-T-{s}; our photos 13-0530 show the "pure copper superconductivity" pack; the page does not use the name "Super-fine Sensor Repair"', f'900M-T-{s}')

# tools, glues
add('7810981', [914, 1937, 'f:00025221'], 'CP7 screen splitter')
add('7810664', ['f:00028564'], 'R7 white 60 ml')
add('7806539', [1277, 9], 'E8000 15 ml transparent', '15ml')
add('7810666', ['f:00025153', 1966], 'Super X black 60 ml', '60ML Black')
add('7806538', [9], 'maker family page B7000-T7000-T8000-E8000-T9000, 15/50/110 ml; colour not stated in text', '15ml', True)
add('7806541', [1458, 1965], 'X-MAX 15 ml black', '15ML Black')

# mats
add('7806443', [1063], 'V41 280x200mm'); add('7806444', [1065, 'f:00011999'], 'V42 340x230mm'); add('7806445', [1069, 'f:00012000'], 'V43 350x250mm')
add('7806446', [1070, 'f:00012001'], 'V51 450x300mm'); add('7806447', [3150, 'f:00028150'], 'V58 480x340mm'); add('7806448', ['f:00028507'], 'V59 300x200mm')
add('7806449', [3145], 'V61 480x360mm'); add('7806450', ['f:00015465'], 'V70 512x363mm'); add('7806451', ['f:00018610'], 'V73 550x350mm')

# solder mask, conductive paint
add('7806525', [985, 1896, 'f:00039551'], 'UVH900-LY green: pages found show the 10cc code on the maker page (as LVH900-LY 10CC Green); check volume on the gotronik page', 'LVH900-LY 10CC Green')
for pid, v, cb in (('7806569', '0.2ml', '00011940'), ('7817121', '0.5ml', '00011818'), ('7817122', '1.0ml', '00002355')):
    add(pid, ['f:' + cb, 1899], f'DJ002 {v}', v)
add('7817123', [1899], 'no page lists DJ002 3 ml (maker rows stop at 1.0ml)', '', False)
add('7810606', ['f:00025134'], 'solder mask ink set of 3 cartridges, black 21g (3x7)')
add('7810607', ['f:00025133'], 'solder mask ink set of 3 cartridges, green 21g (3x7)')

# F4 tape
for pid, th, w in (('7810667', '0.13', 10), ('7810668', '0.13', 15), ('7810669', '0.13', 20), ('7810670', '0.13', 25), ('7810671', '0.13', 30),
                   ('7810672', '0.18', 10), ('7810673', '0.18', 15), ('7810674', '0.18', 20), ('7810675', '0.18', 30)):
    add(pid, [2121], f'maker F4 page has the row {th}mm x {w}mm x 10m', f'(Thickness {th}MM) {w}MM*10M')

# microscopes and accessories
add('7810654', [1607], '6558 elite-B11 6.5X-58X')
add('7810656', [1608], 'SE7045-DVS-1 7X-45X')
add('7810658', [787, 1753], 'SUPER XS-B3; akinfo title says 6.7X-45X, our name 6.5X-45X', 'Super XS-B3')
add('7810653', [1802, 1609], 'pages are ROBOT Z4 (head/sets B11, DVS-1); none is the Z4 + ACTION3 camera set', exact=False)
for pid, col, cb in (('7806493', 'black', '00023759'), ('7806494', 'blue', None), ('7806495', 'green', '00023756'),
                     ('7806496', 'pink', '00023747'), ('7806497', 'purple', '00023753'), ('7806498', 'yellow', '00023750')):
    refs = ([('f:' + cb)] if cb else []) + [2101, 100]
    add(pid, refs, f'iMic 3-B11 {col}' + ('' if cb else ': no colour-specific page, maker page says six colours and does not name them in text'), col, bool(cb))
add('7810660', [721, 1530, 1754], 'M6 360 degree swing arm')
add('7810661', [720, 'f:00026251'], 'HG15 linear rail')
PAD = 'u:https://www.diyfixtool.com/products/mechanic-aluminum-alloy-pad-universal-microscope-base-platform'
add('7810662', [PAD], 'family page option "iMat Air: Aluminum Base, 380*300*16mm"; blue colour not stated in text', 'Mechanic iMat Air: Aluminum Base, 380*300*16mm')
add('7810663', [PAD, 499], 'family page gives iMat Max as 380*300*40mm, our name says 16mm', 'Mechanic iMat Max: Universal Sliding Base, 380*300*40mm', False)
add('7806438', ['v:'], 'V6 600W 2-in-1 vacuum pump and compressor')
add('7817108', ['f:00028802'], 'only Super Flash Line USB-C 1.2m 3A found; our card is 120W', '', False)
add('7817109', ['f:00028805'], 'only Super Flash Line USB-C 2m 3A found; our card is 120W', '', False)

# cleaners
add('7810610', [976, 'f:00011945', 1893], 'S One oil 20g')
add('7810608', [971, 14], 'S3 refresher; weight 12g not shown in page text (gsm-forsage sells an 8g S3)', 'S3')
add('7810609', ['f:00028076', 974, 14], 'S9 25g', 'S9')

# solder pastes and solder
add('7810627', [3146, 1865], 'V3S35 217C 20g')
add('7810629', [916, 'f:00025068'], 'ZC50 158C 50g')
add('7810628', [293, 'f:00028545'], 'ZW50 183C 50g')
add('7806490', [219, 1341, 31], 'M60 0.8mm 40g Sn60/Pb40')

# stations and irons
add('7806430', [1264, 'f:00018119'], 'HK-8586D')
add('7806431', [1262, 'f:00012004'], 'HK-8507D')
add('7806425', ['f:00011885'], 'HK-936 45W AC24V (not the D+ variant)')
add('7806426', ['f:00014989'], 'HK-936D+ 60W')
add('7806427', [3147, 'f:00011886'], 'HK-858D (abest); gsm-forsage page is titled HK-858, same 650W')
add('7806432', [2106, 60], 'T-12 75W 180-450C', 'T-12')
add('7806433', [1537, 'f:00011890', 57], 'T12 Pro 75W')
add('7806439', [2103, 1679, 'f:00040814'], 'HK-990 90W 180-500C')
add('7806440', [3148, 3149], 'HK-762 60W')
add('7817120', [812, 1713, 'f:00027858'], 'Mini 210 40W Type-C')
add('7806441', [1322, 'f:00024248'], 'HK-M stand with metal sponge')
add('7806442', ['f:00024249'], 'HK-B stand')

# fluxes
add('7810645', [214, 'm:mechanic-flux-paste-223-10cc', 'f:00019204'], '223 10cc; pusher P09 included is not shown on these pages (bundle of our card)', '10cc')
add('7810646', ['m:559-highly-reactive-flux-paste-10cc-mechanic', 986], '559 10cc; pusher P09 included is not shown on these pages (bundle of our card)', '10cc')
add('7806492', ['m:mechanic-flux-paste-559-100g-blue-bottle'], '559 100g jar', '100g')
add('7806514', ['f:00026324'], 'MCN-UV10 10cc with pusher')
add('7810638', ['f:00006210'], 'MCN-UV10 10cc')
add('7806515', [201, 981, 'f:00021775'], 'UV80 60g (pages write UV80; our name MCN-UV80)')
add('7810647', [330], 'P23 10cc')
add('7810642', [1383, 'f:00028560', 585], 'Q80 72g')
add('7810640', ['f:00021773'], 'RMA-UV35 5cc')
add('7810639', ['f:00008725'], 'RMA-UV11 10g (the UV11BL black page is another product)')
add('7810641', [627, 'f:00028559'], 'Q60 10cc')
add('7806523', [333, 'f:00038012'], 'P59 10cc; colour (white) not stated in page text')
add('7810650', [1455], 'Z-100 liquid flux 1 l')
add('7806526', ['f:00019221'], 'P09 aluminium piston 65x13.5mm')

# tweezers, probes, cables, screwdriver
add('7806412', [1288, 'f:00011968'], 'ESD-15')
add('7806413', [1467, 'f:00028522', 1919], 'TI-15', 'TI-15')
add('7806423', ['f:00011900'], 'W11 probes')
add('7806424', ['f:00011901', 1326], 'W12 cables with alligator clips')
add('7806048', ['f:00011902'], 'W13 probes')
add('7817110', [1731], 'maker SL08 page: title and images only', 'SL08')
add('7817111', ['f:00028807', 1730], 'SL09 C-C 60W 1m')
add('7817112', ['f:00028808', 1729], 'SL10 A-C 100W 1.2m')
add('7817113', ['f:00028809', 1728], 'SL11 3-in-1 100W 1.2m')
add('7817114', ['f:00028810', 1727], 'SL12 C-Lightning 30W 1.2m')
add('7817115', ['f:00028811'], 'FD01 A-C 120W 1.2m')
add('7817116', ['f:00028812'], 'FD02 C-C 120W 1.2m')
add('7817118', [903, 1706, 'f:00026802'], 'ES240 SE; gsm-forsage states 200mAh, our name 500mAh (500mAh is stated for non-SE ES240) - check')

# holders, separator, wires, cloths
add('7806411', [1936, 'f:00027050'], 'G-Fix Air')
add('7811010', [731, 1935], 'MK1 SE')
add('7806437', [1244, 'f:00016758'], 'MC998 7.5in 230W 0-120C')
add('7811028', [702, 'f:00028578'], 'FS205 0.005mm 200m')
add('7811059', [740], 'FX202 0.02mm 200m')
add('7811060', ['u:https://www.diyfixtool.com/products/mechanic-jump-wire-for-phone-pcb-cpu-chip-repair'], 'family page has variant FX201 0.01mm; length not stated per variant in text', 'FX201 0.01mm')
add('7806527', [1348, 1051, 1878], 'FX-9 0.02mm 200m')
add('7810676', [783, 1979], 'HK5090 10x10cm 50 pcs', '4 inches (50 pieces) 10x10cm')
add('7810680', ['f:00025219'], 'super fine dust-free 10x10cm 50 pcs (wet microfiber)')
for pid, d, g in (('7810681', '0.028', 1033), ('7810682', '0.03', 1025), ('7810683', '0.035', None), ('7810684', '0.04', 1031), ('7810685', '0.05', 1029)):
    add(pid, ([g] if g else []) + [1876, 164], f'iLine X: pages found show 200m spools or no length; our spool is 100m (label on our photo 12-0427)', f'{d}mm', False)
for pid, d, g in (('7810686', '0.1', None), ('7810687', '0.03', 1080), ('7810688', '0.04', 1106), ('7810689', '0.05', 1105), ('7810690', '0.08', 1110)):
    add(pid, ([g] if g else []) + [163], f'JGS02: dealer pages are 100m, maker page has no length in text; our card is 200m', f'{d}mm', False)

SKIP_SPEC = ('Name', 'Email', 'Mobile No.', 'Specification', '')

def specs_of(i):
    rows = [r for r in i['specs'] if r[0] not in SKIP_SPEC and r[1]]
    if not rows:
        for line in i['features'].split('\n'):
            m = re.match(r'^\s*[-*~]?\s*([^:\uff1a]{2,40})[:\uff1a]\s*(\S.*)$', line)
            if m and not re.match(r'(DIM|Dimensions|G\.?W|Gross Weight|QTY|QTT|Quantity|Bag dimensions|Features|Usage|http)', m.group(1).strip(), re.I):
                rows.append([m.group(1).strip(), m.group(2).strip()])
    return rows

def kit_of(i):
    m = re.search(r'(?is)(?:package (?:includes|contents?|list)|set includes|packing list|what\'?s in the box)\s*[:\uff1a]?\s*\n(.{3,600})', i['features'])
    out = []
    if m:
        for line in m.group(1).split('\n'):
            line = line.strip(' -*~\u2022')
            if not line or len(line) > 90 or line.endswith(':'):
                break
            out.append(line)
    return out

out = {}
for pid, (refs, exact, why, row) in M.items():
    pages = [ref(r) for r in refs]
    p = pages[0]
    rec = dict(name=CARDS[pid][3], url=p['url'], src=p['src'], raw=p['raw'], model_on_page=p.get('model') or p['name'], exact=exact, why=why, row=row,
               specs=specs_of(p), kit=kit_of(p), features=p['features'][:3000], images=p['images'], ean=p.get('ean', ''), mpn=p.get('mpn', ''))
    also = [dict(url=a['url'], src=a['src'], raw=a['raw'], model_on_page=a.get('model') or a['name'], specs=specs_of(a), kit=kit_of(a),
                 features=a['features'][:3000], images=a['images']) for a in pages[1:]]
    if also:
        rec['also'] = also
    out[pid] = rec
assert set(out) <= set(CARDS)
json.dump(out, open(BASE + '/facts/Mechanic_web.json', 'w'), ensure_ascii=False, indent=1)

ex = [k for k in out if out[k]['exact']]
no = [k for k in out if not out[k]['exact']]
none = [k for k in CARDS if k not in out]
lines = [f'Mechanic web: cards {len(CARDS)}; with a page {len(out)} (exact {len(ex)}, not exact {len(no)}); none {len(none)}.',
         'Primary page by site: ' + str(dict(collections.Counter(out[k]['src'] for k in out))),
         'All sites in records (primary + "also"): ' + ', '.join(sorted({p['src'] for k in out for p in [out[k]] + out[k].get('also', [])})),
         'Maker sites: mechanic.hk (old catalogue) and webshopmechanic.com (current maker catalogue, same owner HONG KONG MECHANIC METAL TECHNOLOGY);',
         'mechanicgroup.cn answers HTTP 430 (WAF) to page requests direct and via proxies; only its sitemap was fetched.',
         f'Exact records without any spec row on any page: {sum(1 for k in ex if not out[k]["specs"] and not any(a["specs"] for a in out[k].get("also", [])))}'
         ' (facts then are only in "features" text or in the page images).',
         '', 'Not exact:'] + [f'  {k} {CARDS[k][3]} -- {out[k]["why"]}' for k in no] + ['', 'No page:'] + [f'  {k} {CARDS[k][3]}' for k in none]
lines += ['', 'Doubts to check:',
          '  7807507 "888" mini 2-in-1: our photos 13-0109 show HandsKit 8878D, not Mechanic.',
          '  7806420: our name DSP30DS, all pages DSP30D5.',
          '  7817118: ES240 SE battery 500mAh (our name) vs 200mAh (gsm-forsage).',
          '  900M tips: series matched by our own photos (see "why"); gold series link is the weakest.',
          '  Maker pages keep carton data (DIM / G.W / QTY) in "features"; do not use it as product size or weight.',
          '  Images are dealer/maker URLs, not checked one by one for watermarks or for the exact size variant.']
open(BASE + '/facts/Mechanic_web_summary.txt', 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
