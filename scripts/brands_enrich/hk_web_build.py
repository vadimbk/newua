#!/usr/bin/env python3
"""Build facts/HandsKit_web.json from the parsed pages and the hand-made card -> page map."""
import json, re
from collections import Counter
R = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
P = json.load(open(R + 'src/hk_web_pages.json'))
C = json.load(open(R + 'rest_HandsKit.json'))['HandsKit']
SHOP = json.load(open(R + 'facts/HandsKit_shop.json'))

def key(p):
    m = re.search(r'/p(\d+)[-/]', p['url'] or '')
    if p['src'] == 'prom.ua':
        return 'p' + m.group(1)
    if p['src'] == 'rozetka.com.ua':
        return 'r' + m.group(1)
    if p['src'] == 'hotline.ua':
        return 'h:' + p['raw']
    return p['url']
D = {key(p): p for p in P}
# page keys in the order of the first parse (the integers below point into this list)
OLD = json.load(open(R + 'src/hk_web_index.json'))

def hot(part):
    return next(k for k in D if k.startswith('h:') and part in k)

# card id: page (int = index in the first parsed list, str = page key)
EXACT = {
    901682: 353, 901672: 52, 901676: 25, 901675: 24, 901683: 354, 901679: 58, 901670: 36, 901681: 4,
    901674: 26, 901673: 118, 901677: 56, 901671: 339, 901678: 340, 901667: 145, 901680: 342, 901668: 23, 901669: 51,
    7806565: 210, 7806566: 226, 7806567: 225, 7811024: 306, 7811023: 396, 901654: 'p1280037220',
    901688: 18, 901689: 19, 901692: 37, 901690: 20, 901691: 21, 7807499: 85, 7794197: 61, 7806554: 343, 7792634: 84, 7793248: 136,
    7794264: 'p2908104616',
    7792527: 'p2733741250', 7792528: 'p1667418964',
    7806571: 315, 7806574: 313, 7806575: 318, 7796952: 400,
    7792530: 312, 7792529: 316, 7792535: 48, 7792532: 'p1968082538', 7792533: 181, 7792534: 'p2166935213', 7792531: 'p1968622001',
    901698: 'p1194806897', 901697: 'p1455402530', 7811018: 'p2060992126',
    7790404: hot('dimopoglinach'), 7796948: hot('usb_akumulyat'),
    7816209: 'p1057503652', 892215: 'p2472731432', 901650: 'p3312166505',
    7796943: 250, 7796944: 249, 7798925: 202, 901659: 141, 879204: 147, 7794249: 122,
    7794256: 128, 902275: 135, 7799738: 'p3202462124', 7807508: 227, 7798800: 189, 7796925: 243,
    7807825: 'p2357797330', 7796923: 'p2357768910', 7794251: 325, 892163: 'p2669720917', 902750: 38, 7794254: 197,
    7794253: 'p2007516667', 7794252: 'p2293750751', 892161: 'p1023285253', 7794246: 297, 7794250: 157,
    898126: 11, 898127: 3, 898128: 16, 898129: 12, 898130: 6, 898131: 326, 902209: 324, 902210: 13, 902211: 31, 898132: 64,
    898133: 43, 902212: 79, 902213: 80, 7796926: 169, 7794262: 139, 901664: 323, 901666: 348, 7798801: 257, 898137: 65,
    7790389: 103, 7790390: 104, 7790388: 102, 7790391: 105, 7790392: 106, 7790393: 95, 901686: 70,
    7798785: 190, 7796931: 100, 7796932: 'p3312164696',
    7796929: 'p2097181318', 7792609: 'p3312168536', 7792610: 'p2495143735',
    7807497: 'p3013387197', 7807498: 'p2902766820', 7794219: 'p2169023409', 7799733: 213, 7796788: 176, 7796904: 170, 7798926: 296,
    7799735: 'p1755909762', 7796809: 60, 7796813: 185, 7790403: 123, 7790398: 109, 7790397: 'p2123266982',
    7790394: 191, 7794218: 277, 7796928: 127, 7806562: 165,
    7806560: 'p990283546', 7811017: 'p2383785372',
    897688: 42, 902757: 101, 902755: 46, 7796808: 'p1635870387', 7794244: 129, 7794226: 155, 7798792: 195,
    7807502: 244, 7807504: 245,
    902758: 55, 7794210: 86, 7807823: 99, 7794280: 239, 7794278: 237, 902749: 39, 892128: 392, 7796779: 360, 7799732: 362,
}
WHY = {
    7806567: 'only page found with the knife shape',
    901679: 'blister set black 900M-K, article 13-0541-3; our "5 mm" is in the page title',
    7796948: 'title only, no specs on the page',
    7790404: 'title only, no specs on the page',
    902749: 'code 927 and the same kit (display iron, stand, 5 tips, solder); page is 90 W, our name gives no wattage',
    902757: 'same product type, 12 V and tips; no article code on the page to compare',
    901659: 'same article 13-0223; page adds 8pin, stations 8858/858/878/898D',
    7798800: 'T245 24V 6A version; the attribute block says 72 W while the text says 120 W',
    7790397: 'page model DT-33D, same article 12-1310',
    7792531: 'page calls SP-307 (227 C) lead-free; our name says STP-307, leaded',
}
# card id: (page, reason it is NOT an exact match)
NOT = {
    7806568: (222, 'page title is 927 200W "No 4" (cone); rounded shape is not stated, article not shown'),
    7796938: ('p1412475261', 'T12-I for the T12 station (article 13-0539-4); our card is article 13-0555-1 for T12P mini'),
    902747: ('p2007490575', 'page model is 878D; our card says 8878D'),
    7798798: ('p2357768910', 'page 8245 is the C245 version (article 13-0132); our card is article 13-0127, iron type not stated'),
    7798799: (189, 'page is T245 with 24V 6A power supply; our card is the AC-220V version'),
    7796924: (280, 'page says T12P mini 72 W; our card says 70 W'),
    7796927: (356, '18650 iron with stand; page gives no model code and no solder in the kit'),
    892130: (14, 'article 13-0355 and 60 W match, but the code C2360 is not on the page'),
    7794258: (216, 'page handle is 5pin (article 13-0215); our card says 6pin'),
    7799739: (108, 'page 218A has a spring and a sponge; our card says 218A with brass shavings'),
    7796817: ('p3080113771', 'page is Handskit J.30038 needle tips; our name has no code'),
    901684: ('p1638676233', 'page is the 4-nozzle set for 8858D, article 13-0551; our card is article 13-0631, station not named'),
    901685: ('p773689427', 'page is the 7-nozzle set for 8858D, article differs (13-0259 vs 13-0632)'),
    7796781: ('p2573134962', 'article 12-0026, but page says 250-480 C and lists a different item count; our card: 450 C, 39 items'),
    7794227: (131, 'article 12-0747, but page is 6093B with 70 items; our card says 46 in 1'),
    7794228: (130, 'article 12-0748, but page is 6092C with 70 items; our card says 68 in 1'),
    7794223: (301, 'page is a HandsKit 30-item set; article and contents not comparable with our card'),
    7794224: (183, 'page is a Handskit 40-item set; article and contents not comparable with our card'),
}
# later search rounds: these replace or extend the first map
EXACT.update({
    901651: 'p1280017210', 901652: 'p1280034389', 901653: 'p1209734337', 901655: 'p1280038271',
    7790378: 'p1870247988', 7790379: 'p2526890681',
    7798786: 'p2457502072', 7806570: 'p2794298038', 7806572: 'p2793913273', 7806573: 'p2698158273',
    7792531: 'p2363236435', 7794222: 'p2123266656', 7794213: 'p1635870389', 7794211: 'p1635870390', 7794212: 'p3229587357',
    901693: 'p1136822541', 7794223: 'p2792986256', 7794227: 'p2123266661', 7794226: 'p2123266660',
    7807501: 'p2902766507', 7807503: 'p2902766509', 7807505: 'p2902766511', 7807506: 'p2902766512',
    7794217: 'p2086438667', 7794218: 'p3071649996', 7794216: 'p1669145248', 7790395: 'p1815506039',
    898132: 'p975816523', 902212: 'p3312162642', 902213: 'p975816517', 7811024: 'p3008794776',
    7796922: 'p2357750609', 902747: 'p2007483859', 902748: 'p1514748545', 7811017: 'p1967901766',
    7799739: 'p2532084509', 7796933: 'p1657388456', 7790387: 295, 7796780: 'p2573132284',
})
for i in list(EXACT):
    NOT.pop(i, None)
WHY.pop(901655, None)
WHY.update({
    7792531: 'page: STP-307, Sn99 Ag0.3 Cu0.7 (lead-free); our name says leaded',
    7794223: 'page says "31 in 1", our card 30 items; article 12-0743 equal',
    7806567: 'only page found with the knife shape',
})
NOT.update({
    7796938: ('p2327619734', 'article 13-0555-1 matches, but the page names the tip SH-I (for HandsKit T12P); our card says T12-I'),
    902759: ('p1156616419', 'generic HandsKit strip-and-crimp pliers, no model code on either side'),
    901703: ('p2003037257', 'page is 26AWG black on a 305 m reel; our card is 1 m'),
    901704: ('p2003039163', 'page is 26AWG red on a 305 m reel; our card is 1 m'),
    7807068: ('p2003035013', 'page is 28AWG black on a 305 m reel; our card is 1 m'),
})
for i, c in ((7796951, 'p2597026353'), (7796954, 'p2597030564')):
    EXACT[i] = c
EXACT[7796925] = 293
WHY[901666] = "title matches 12V 35W 912; the page attribute table contradicts it (Zhongdi, 220 V, 40 W): do not use those attribute rows"
for i, c, n in ((7796951, 'p2597026353', 'CP-2015'), (7796954, 'p2597030564', 'CP-3515')):
    EXACT.pop(i)
    NOT[i] = (c, 'page is %s braid on a spool; the 1.5 m length of our card is not stated' % n)
AD = re.compile(r'https?://|www\.|radio82|\+38|\(0\d\d\)|знижк|Запрошуємо|Наш сайт|Перехід на сайт|Дякуємо|замовлення', re.I)

def lines(p):
    return [x for x in p['text'].split('\n') if not AD.search(x)]

def specs(p):
    out = [list(x) for x in p['specs']]
    for ln in lines(p):
        m = re.match(r'^[-\u2022\u2713\s]*([^:|]{2,70}?)\s*(?::|\s\|\s)\s*(.{1,200}?)[;.]?$', ln)
        if m and not re.match(r'(Артикул|Увага|Зверніть)', m.group(1), re.I) and list(m.groups()) not in out:
            out.append(list(m.groups()))
    return out

def kit(p):
    if p.get('kit'):
        return p['kit']
    out, on = [], False
    for ln in lines(p):
        m = re.match(r'^\W*(Комплектація|Комплект поставки|Комплект постачання|Комплектация|В комплекті|У комплекті|Комплект|У наборі|До складу набору входить|Package List|Склад набору)\s*(?:входить)?\s*[:\u2014-]?\s*(.*)$', ln, re.I)
        if m and len(ln) < 250:
            on = True
            if m.group(2):
                out.append(m.group(2))
            continue
        if on:
            if re.match(r'^\W*(Характеристики|Технічні|Особливості|Опис|Переваги|Застосування|Specifications|Features)', ln, re.I) or len(ln) > 120 or ln.endswith(':'):
                on = False
            elif len(out) < 40:
                out.append(ln)
    return out

res = {}
for i, model, qty, name in C:
    i = int(i)
    if str(i) in SHOP or (i not in EXACT and i not in NOT):
        continue
    ref, why = (EXACT[i], None) if i in EXACT else NOT[i]
    p = D[OLD[ref] if isinstance(ref, int) else ref]
    art = model[4:].split(',')[0].strip().lstrip('-')
    psku = p['sku'].strip().upper().replace('EMT-', '')
    ev = 'page names HandsKit; title "%s"' % p['title'].strip()
    if art and (psku == art.upper() or art in p['title']):
        ev += '; shop article %s equals our EMT article' % (p['sku'].strip() or art)
    if i in WHY:
        ev += '; ' + WHY[i]
    if p['seller'] == 'РАДІО SHOP':
        ev += '; seller is prom "RADIO SHOP" (may be our own listing, not independent)'
    brand = dict((a, b) for a, b in p['specs']).get('Виробник', '')
    if brand and not re.search(r'hands?\s?kit', brand, re.I):
        ev += '; page attribute "maker" says "%s"' % brand
    code = re.findall(r'\b(?:900M-[A-Z0-9.]+|[A-Z]{1,4}-?\d{1,4}[A-Z+]*(?:-[A-Z0-9]+)*|\d{3,4}[A-Z]{0,2}\+?(?![\d\u0400-\u04ff]| ?[WВ]))', p['title'])
    url = p['url']
    if p['src'] == 'hotline.ua':
        m = re.search(r'(?:canonical"\s+href|og:url"\s+content)="([^"]+)"', open(R + p['raw']).read())
        url = m.group(1) if m else 'https://hotline.ua/ua/brands/handskit/'
    res[str(i)] = {
        'name': name, 'url': url, 'src': p['src'], 'raw': p['raw'], 'model_on_page': code[0] if code else '',
        'exact': why is None, 'why': ev if why is None else why + '; ' + ev, 'row': '', 'specs': specs(p), 'kit': kit(p),
        'features': '\n'.join(lines(p))[:3000], 'images': p['images'], 'ean': p.get('ean', ''), 'mpn': p.get('mpn', ''), 'seller': p['seller']}
json.dump(res, open(R + 'facts/HandsKit_web.json', 'w'), ensure_ascii=False, indent=1)
rest = [c for c in C if str(c[0]) not in res and str(c[0]) not in SHOP]
ex = sum(v['exact'] for v in res.values())
print('cards', len(C), 'in shop file', sum(str(c[0]) in SHOP for c in C), 'exact', ex, 'not exact', len(res) - ex, 'none', len(rest))
print('src', Counter(v['src'] for v in res.values()))
print('exact without specs', sum(v['exact'] and not v['specs'] for v in res.values()), 'our-shop seller', [k for k, v in res.items() if v['seller'] == 'РАДІО SHOP'])
print('mapped but not in output', [i for i in list(EXACT) + list(NOT) if str(i) not in res])
with open('/tmp/claude-33/s/325420260243/scratchpad/check.txt', 'w') as f:
    for k, v in res.items():
        print(k, int(v['exact']), v['name'].replace('HandsKit ', '')[:70], '=>', v['why'].split('title "')[1].split('"')[0][:90], len(v['specs']), file=f)
with open('/tmp/claude-33/s/325420260243/scratchpad/none.txt', 'w') as f:
    for c in rest:
        print(c[0], c[1][4:], c[3].replace('HandsKit ', '')[:70], file=f)
