#!/usr/bin/env python3
"""Build facts/YIHUA_gz.json from the parsed factory, maker Alibaba and dealer pages. Run with python3 -I."""
import json, re
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
F = json.load(open(B + 'src/yihua-gz/parsed.json'))
FL = [v for k, v in sorted(F.items(), key=lambda x: x[1]['title'])]
A = {k.rsplit('_', 1)[1][:-5]: v for k, v in json.load(open(B + 'src/alibaba-yihua/parsed.json')).items()}
R = json.load(open(B + 'src/yihua-gz-second/rcs/parsed.json'))
NAMES = {str(r[0]): r[3] for r in json.load(open(B + 'rest_YIHUA.json'))['YIHUA']}
KITMARK = ['Standard Configuration', 'Package Includes', 'package include', 'Package include', 'Packing list', 'Packing List', 'Package list', "What's Included"]

def pairs(lines):
    out = []
    for l in lines:
        l = l.strip(' ·•*')
        m = re.match(r'^([^:：|]{2,55}?)\s*[:：]\s*(\S.{0,200})$', l)
        if m and not l.startswith(('http', '(')) and not re.match(r'^\d+[.)]', l):
            out.append([m.group(1).strip(), m.group(2).strip()])
    return out

def table(text, col):
    """Rows 'name | v1 | v2'. col = model header cell to pick (None: single column or per-part table)."""
    out, head = [], None
    for l in text.split('\n'):
        if ' | ' not in l:
            continue
        c = [x.strip() for x in l.split(' | ')]
        if c[0].lower() in ('model', 'model number', 'item', 'mode', 'model.'):
            if col and col in c:
                head = c; out.append([c[0], col]); continue
            if c[0].lower() == 'item':
                head = c; continue
            if len(c) == 2:
                head = None; out.append(c); continue
            head = c; continue
        if len(c) == 2:
            out.append(c)
        elif head and col and col in head and len(c) == len(head):
            out.append([c[0], c[head.index(col)]])
        elif head and head[0].lower() == 'item' and len(c) == len(head):
            out += [['%s (%s)' % (c[0], head[i]), c[i]] for i in range(1, len(c)) if set(c[i]) != {'-'}]
        else:
            out.append([c[0], ' | '.join(c[1:])])
    return [p for p in out if p[0] and p[1] and len(p[0]) < 60 and len(p[1]) < 200][:60]

def kit(text):
    for k in KITMARK:
        i = text.find(k)
        if i < 0:
            continue
        out = []
        for l in text[i:].split('\n')[1:16]:
            if re.search(r'\b\d+\s*(pc|pcs|set)\b', l, re.I) or l.startswith('*') or re.search(r'[:：]\s*\d+$', l):
                out.append(l.strip(' *'))
            elif out:
                break
        if out:
            return out
    return []

def factory(i, col=None, img=None):
    v = FL[i]; t = v['text']
    specs = table(t, col)
    for p in pairs(t.split('\n')):
        if p not in specs and len(p[0]) < 40 and not p[0].lower().startswith(('feature', 'note', 'applicable', 'step')):
            specs.append(p)
    imgs = v['images']
    if img:
        imgs = [u for u in imgs if re.search(img, u.split('/')[-1], re.I)]
    feat = '\n'.join(l for l in t.split('\n') if ' | ' not in l and l != 'SPECIFICATION')[:3000]
    return {'url': v['url'], 'src': 'yihua-gz.com', 'raw': v['raw'], 'model_on_page': v['title'], 'specs': specs,
            'kit': kit(t), 'features': feat, 'images': imgs, 'ean': '', 'mpn': ''}

def ali(i):
    v = A[i]
    specs = [[k, str(x)] for k, x in v['attrs'] if k and x]
    return {'url': v['url'], 'src': 'gz-yh.en.alibaba.com', 'raw': v['raw'], 'model_on_page': v['title'], 'specs': specs,
            'kit': [], 'features': '', 'images': v['images'], 'ean': '', 'mpn': ''}

def rcs(c, pdf=None):
    v = R[c]; body = v['body']
    d = body[body.find('Опис:') + 5:].strip() if 'Опис:' in body else body
    lines = d.split('\n')
    specs = pairs(lines[1:])
    if len(specs) < 2:
        specs += pairs([x for x in re.split(r'(?<=\.)\s+', d.replace('\n', '. '))])
    out = {'url': v['url'], 'src': 'rcscomponents.kiev.ua', 'raw': v['raw'], 'model_on_page': v['title'], 'specs': specs,
           'kit': [], 'features': d[:3000], 'images': v['images'], 'ean': '', 'mpn': ''}
    if pdf:
        name = next(p for p in v['pdfs'] if pdf in p).rsplit('/', 1)[1][:-4]
        t = open(B + 'src/yihua-gz-second/rcs/pdf/' + name + '.txt', errors='ignore').read()
        out['pdf'] = 'save/brands_20261222/src/yihua-gz-second/rcs/pdf/' + name + '.pdf'
        for p in pairs([re.sub(r'\s{3,}.*', '', l.strip()) for l in t.split('\n')]):
            if p not in out['specs'] and len(p[0]) < 40 and not p[0].lower().startswith(('fearure', 'feature', 'note', 'applicable', 'step', 'method', 'http')):
                out['specs'].append(p)
    return out

out = {}
def add(pid, main, why, exact=True, row='', more=()):
    pid = str(pid)
    e = {'name': NAMES[pid]}
    e.update(main); e.update({'exact': exact, 'why': why, 'row': row})
    if more:
        e['more_sources'] = list(more)
    if not exact:
        e['images_note'] = 'page is not an exact match: do not take specs or photos without a check'
    out[pid] = e

T = 'model code is in the factory page title'
D = 'dealer page with the same RCS code as in the card upc'
DM = 'dealer page, same model code in the product title'
AL = 'model code is in the maker store (Alibaba) product title'
# lab power supplies
for p in (7788870, 7790437):
    add(p, factory(11), T + ' (3010D-III, 30V 10A). Factory page: 300 W; dealer (RCS180221) says 350 W', more=[rcs('180221')])
add(895815, ali('62229374753'), AL, more=[rcs('128456'), ali('1684597976')])
add(895816, ali('1890647127'), 'store page title and Model Number say 1502DD+ (page title adds "RF")')
add(7806543, rcs('178247', '1505D-IV'), DM + ' (1505D-IV)', more=[factory(2, img='1505D')])
add(7790436, factory(8), T + ' (3005D-III)')
add(904227, rcs('178248', '3005D-IV'), D)
add(7806544, factory(6), T + ' (3005D V PRO)', more=[rcs('207539')])
add(7793980, rcs('199019'), DM + ' (3010D IV, 400 W; card says 350 W)')
for p, m, c in ((895817, '305D-II', '305D-II'), (902231, '305D-III', '305D-III')):
    add(p, factory(15, img=m + '8'), 'family page 305D-I/II/III lists this revision', row=m)
add(901728, rcs('128465'), D + ' (305DA)')
add(7806545, rcs('210081'), DM + ' (605D-III)')
add(895822, factory(2, img='1503D'), 'family page 1503D-II/1505D, title names 1503D-II', row='1503D-II')
add(7790438, rcs('133684'), 'dealer title 1502D+ with USB output and 15 V 35 W; card says 1502D+USB', more=[rcs('221480')])
add(7807482, factory(14), T + ' (305D V)')
add(895819, factory(16, img='603D'), 'family page 602D/603D/605D lists this model', row='603D')
add(895820, factory(16, img='605D'), 'family page 602D/603D/605D lists this model', row='605D', more=[ali('255016470')])
# stations
add(904241, factory(0), T + ' (1000A)', more=[rcs('133682', '1000a')])
add(895796, factory(130, img='852'), 'family page 852/852D/852D+ fan type; card says turbine fan. The card upc RCS201158 is a DIAPHRAGM pump 852 at the dealer: check which one is on the shelf', row='852 (brushless fan)')
add(895797, factory(130, img='852D'), 'family page 852/852D/852D+ fan type lists 852D+. Page table says one LED display, card says 2 displays', row='852D+ (brushless fan)')
add(7806548, factory(131), T + ' (852D++, two LED displays)')
add(895802, factory(32), T + ' (862D+)', row='862D+', more=[rcs('133679', '862dplus')])
add(895805, ali('62215078035'), AL + ' (862DA+)', more=[ali('62260949031')])
add(895800, factory(134), 'family page 878/878A/878AD/878D lists 878', row='878')
add(895801, factory(137), 'family page 898D/898D+ lists 898D+', row='898D+', more=[ali('62218051532')])
add(895798, rcs('133677', '902d-datasheet'), D + ' (902D)', more=[ali('1684100950')])
add(7807485, factory(40), T + ' (902D-IV)', more=[rcs('212933', '902D-IV')])
add(7806550, factory(89), 'factory page "948 basic version". Card says 948 with one display: compare the photo (948-I and 948-III are other models)', more=[ali('1600669395756')])
add(895803, factory(139), 'family page 992D/992D+ lists 992D+', row='992D+', more=[rcs('133681', '992dplus')])
add(869603, factory(139), 'family page 992D/992D+ lists 992D', row='992D')
add(895795, factory(49, img='926[^L]'), 'family page 926/926LED/926LED-II; row 926 (200-500 C, 60 W) equals the card', row='926', more=[rcs('128480', '926-datasheet')])
add(7806547, factory(49), 'card says 926LED V2; page has 926LED and 926LED-II, the code "V2" is not written', False, '926LED-II (assumed)')
add(7790440, factory(55), 'page is 927-IV station; the card set with magnifier and third hand is not confirmed by the page text', more=[ali('1600226435308')])
add(902010, rcs('128484', '938-datasheet'), D + ' (938)')
add(7807486, factory(112), 'table column 982-I (rated 40 W with C210 handle)', row='982-I, 210 handpiece')
add(7807487, factory(112), 'table column 982-I (rated 120 W with C245 handle)', row='982-I, 245 handpiece')
for p in (7807486, 7807487):
    out[str(p)]['specs'] = table(FL[112]['text'], '982-I')
add(895794, factory(44), T + ' (908D)')
add(902009, factory(45), T + ' (908D-II)', more=[rcs('160032', '908d')])
add(895812, factory(125), T + ' (9936)', more=[rcs('128489')])
add(7796920, factory(100), 'table column 948DQ-II', row='948DQ-II', more=[rcs('186484', '948D_Q-2')])
add(895806, factory(132), 'family page 853DA/853D/853D+ series lists 853D+', row='853D+', more=[rcs('115522', '853d5a')])
add(7793981, factory(18), 'factory 813 3-in-1 bundle page; it offers 1505D-IV (15 V 5 A, as on the card) or 3005D-IV. The bundled station revisions (939D+-IV, 993DM-IV) may differ from the card', row='813 with 1505D-IV', more=[ali('1600333202409')])
add(902008, factory(106), 'page is the 960-II hand iron; card is a "960-I" station', False)
del out['902008']
add(898320, rcs('180214', '900H'), D + ' (900H)', more=[factory(39)])
add(902013, factory(104), T + ' (959D). The page is the US version (110-127 V): mains rows do not apply to our 220 V card')
add(895813, factory(34), T + ' (8858)', more=[rcs('128476', '8858-datasheet')])
add(7788556, rcs('171197'), D + ' (8858 II, 140 W, 150-250 C)')
add(902017, factory(24, col='853AA', img='853AA[^A]'), 'table column 853AA', row='853AA', more=[rcs('128469', '853aa-datasheet')])
add(898321, factory(23), T + ' (853A)', more=[rcs('128468'), ali('62231400754')])
add(902012, rcs('150785'), D + ' (8509; the factory page is 8509-I, another revision, not used)')
add(895808, factory(19), 'family page 850/850AD lists 850AD', row='850AD')
# irons and hand tools
add(895049, ali('62233243356'), 'maker store 830 page is the 30 W version; card is 40 W', False)
add(895048, ali('62233243356'), AL + ' (830, 30 W)', more=[factory(17, img='830')])
out['895049'] = dict(out['895048'], name=NAMES['895049'], exact=True, row='40W', why='factory series page 800/900 lists 30/40/60 W and shows 830; the store page given here is the 30 W version', **factory(17, img='830'))
add(902236, ali('62231887721'), AL + ' (840, 40 W)', more=[ali('681125253')])
add(902237, ali('62233779045'), AL + ' (860, 60 W)', more=[rcs('191440')])
add(895051, factory(41, img='907'), 'family page 907/908 lists 907 (200-450 C)', row='907')
add(895848, rcs('190157'), 'dealer page is 907A-2, card says 907A', False)
add(895052, factory(86), 'family page 947-I/II/III lists 947-I', row='947-I', more=[rcs('186760')])
add(901732, ali('60538660419'), AL + ' (947-II 6 in 1 kit with 5 tips)', more=[factory(86)])
add(902229, ali('1600197270824'), '947-II wood burning kit; the set letter "(A)" is not written on the page', False, more=[ali('1600197179847')])
add(902228, ali('1600196740555'), '947-III wood burning kit (47/48/86 pcs); set "(B)" with 33 tips is not on the page', False, more=[rcs('191436')] if '191436' in R else [])
add(902227, factory(65, col='930 III'), 'table column 930 III', row='930 III', more=[ali('1600233227300')])
add(7793983, factory(106), T + ' (960 II, 30/60 W)', more=[ali('62236550987')])
add(7806552, factory(57, col='928D-III 90'), 'table column 928D-III 90', row='928D-III 90', more=[rcs('149345')])
add(7793982, factory(83), T + ' (946A-II)')
add(895845, factory(129), 'family page 126 series, 6-piece set 126A-126F', row='set of 6')
# other goods
add(895881, rcs('160037'), 'dealer lamp 728LED, card says 728')
add(895882, ali('62248018371'), AL + ' (Magnifying Lamp 708)')
add(7807493, rcs('203303'), 'dealer title C245-2.5K, same code as the card')
add(7805957, rcs('210083'), 'dealer mat 440x310x6.5 mm: size equals the card, code T24, colour and cells are not written', False)
add(895874, rcs('160033'), 'dealer brass wool is YH-08B, card says Y-08C', False)
add(902019, rcs('171202'), 'dealer handle is R208A and lists 858D and 878 as compatible; the card says 208A', False)
for p, c, m in ((895861, '132019', '3C'), (895863, '132013', 'B'), (895860, '132015', 'K'), (895862, '132025', '1.6D')):
    add(p, rcs(c), 'card is a "Black tips T-%s"; page is the ordinary 900M-T-%s tip, black series not confirmed' % (m, m), False)
# family pages: keep only the pictures of the card's own model
for p, rx in (('895800', '878800x800'), ('895806', '853D(?!A)'), ('895808', '850AD'), ('895802', '862D800'), ('895052', '947-1800')):
    out[p]['images'] = [u for u in out[p]['images'] if re.search(rx, u.split('/')[-1])]
json.dump(out, open(B + 'facts/YIHUA_gz.json', 'w'), indent=1, ensure_ascii=False)
ex = [p for p, v in out.items() if v['exact']]
print('entries', len(out), 'exact', len(ex), 'not exact', len(out) - len(ex), 'none', len(NAMES) - len(out))
for p, v in out.items():
    print(p, int(v['exact']), v['src'][:5], len(v['specs']), len(v['kit']), len(v['images']), v['name'][-28:])
print('NONE', ' '.join(p for p in NAMES if p not in out))
