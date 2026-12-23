#!/usr/bin/env python3
"""Compose facts/Daier_web.json from chinadaier.com pages and catalogue PDFs.
PDF rows were transcribed by eye from the rendered catalogue pages."""
import json, re, collections
import daier_web_index as d
import daier_web_parse as P

B = d.B
PDF = 'src/chinadaier.com/pdf/wp-content_uploads_2017_08_%s.pdf'
PDFU = 'https://www.chinadaier.com/wp-content/uploads/2017/08/%s.pdf'
ps = P.pages()
cards = json.load(open(B + '/rest_Daier.json'))['Daier']
out = {}

SLUG = {
    'KFC-A06P2-4.3': 'kfc-06-p-tact-push-button', 'KFC-A06P2-7.0': 'kfc-06-p-tact-push-button',
    'KFC-A06P3-5.0': 'kfc-06-p-tact-push-button', 'KFC-A06P4-5.0': 'kfc-06-p-tact-push-button',
    'KFC-A06T-4.3': 'kfc-06t-h-4-pin-tactile-switch', 'KFC-A06-4.3': 'kfc-06-h-tact-switch',
    'KFC-003C-4.3': 'kfc-003c-h-spst-tactile-switch', 'KFC-004B-2.5': 'kfc-004b-mini-push-button-switch',
    'TST335-2.5': 'tst355-h-miniature-tactile-switch', 'SBH5-9V': '9v-battery-case-sbh-9v',
    'GQ22F-11M': 'push-button-22mm', 'GQ25F-11EM': '25mm-light-button-switch',
    'GQ25F-22EM': '25mm-light-button-switch', 'GQ25H-11M': '25mm-stainless-pushbutton',
    'GQ25H-22M': '25mm-stainless-pushbutton', 'KCD1-10-102': 'kcd1-10-101-rocker-type-switch-t55',
    'KCD1-4-201NW': 'kcd1-4-201w-waterproof-rocker-switch-12v',
    'KCD2-202NW': 'kcd2-2-202w-2-position-rocker-button-switch',
    'KCD2-5-2101': 'kcd2-5-2101n-20-amp-rocker-switch', 'WPC-02': 'wpc-series-rocker-switch-cover',
    'KW1-103-Z1A': None, 'GQ-19B': None, 'GQ-19F': None, 'GQ-19BS-10EM': None, 'GQ-19BS-10EM/S': None,
    'PBS-28B-2J': None, 'PBS-07': None, 'LAS3-16F-11EM': None, 'KN3B-103': None, 'KN3B-202A': None,
    'KN3C-123AA': None, 'R13-507-K': 'r13-507k-16mm-momentary-push-switch',
}

# code, exact, why, row, specs, pdf name, pdf page
def pdfent(pid, name, pdf, page, model, exact, why, specs, row='', url_note=''):
    out[pid] = {'name': name, 'url': (PDFU % pdf) + '#page=%d' % page, 'src': 'chinadaier.com',
                'raw': PDF % pdf, 'pdf_page': page, 'model_on_page': model, 'exact': exact, 'why': why,
                'row': row, 'specs': specs, 'kit': [], 'features': '', 'images': [], 'ean': '', 'mpn': model}

KW1 = [['Rating', '16A 250VAC/20A 125VAC'], ['Contact Resistance', '\u226430m\u03a9'],
       ['Insulation Resistance', '\u2265100M\u03a9 (500VDC)'], ['Dielectric strength', '1500VAC 1Minute'],
       ['Operating Temperature', '-25\u2103 ~ +85\u2103'], ['Ambient Humidity Used', '<85%RH'],
       ['Electrical Life', '\u226510,000 Cycles'], ['Mechanical Life', '\u2265100,000 Cycles']]
ACT = {'1': 'No lever', '2': 'Short lever', '3': 'Middle lever', '4': 'Long lever', '5': 'Arc lever',
       '6': 'Roller lever', '7': 'Long roller'}
KN8 = {'C': ('27', '24.5', '34.8', '2.5', '18', '2.9'), 'D': ('18', '15', '24', '5', '20', '2.3'),
       'E': ('14.5', '11.7', '20.3', '2.9', '15.6', '2'), 'F': ('11.3', '9.5', '15.5', '3', '14.2', '1.6')}
MFA = {'A04': ('\u03c633', '\u03c626', '16'), 'A05': ('\u03c645', '\u03c637.1', '20.3')}
KN3 = [['Contact Resistance', '50m\u03a9 max'], ['Electrical Life', '\u226510,000 Cycles']]

def metal(rating, extra, contact='1NO', op='Momentary', ip='IP67,IK10', temp='-20\u2103~+55\u2103'):
    return [['Switch Rating', rating], ['Contact Configuration', contact], ['Operation Type', op],
            ['IP Degree', ip], ['Operating Temp', temp]] + extra

def from_pdf(pid, name, k):
    m = re.match(r'KW1-103-Z(\d)A$', k)
    if m:
        row = ' / '.join('%s%s' % (k, f) for f in ('100', '150', '200', '300'))
        pdfent(pid, name, 'Micro-switch', 4, k + '100..300', True,
               'catalogue table lists ' + row + ' (suffix = operating force per "How to order", 100=1N, 150=1.5N, 200=2N, 300=3N)',
               [['Actuator', ACT[m.group(1)]], ['Circuit', 'SPDT']] + KW1, row)
        return True
    m = re.match(r'KN-8([CDEF])$', k)
    if m:
        v = KN8[m.group(1)]
        pdfent(pid, name, 'Knob', 2, k, True, 'row %s of the KN-8 Series table' % k,
               [[a, '\u03c6' + b if a in 'ABD' else b] for a, b in zip('ABDEHF', v)] + [['Shaft Dia.', '\u03c66.0 / \u03c66.4']],
               ' | '.join((k,) + v))
        return True
    if k == 'KN106-A':
        pdfent(pid, name, 'Knob', 2, 'KN106-A', True, 'row KN106-A of the KN106 Series (Inner Lock) table',
               [['A', '\u03c617.6'], ['B', '\u03c619'], ['C', '\u03c621.5'], ['H1', '17.3'], ['H2', '18'], ['Shaft Dia.', '\u03c66.0']])
        return True
    m = re.match(r'MF-(A0[45])$', k)
    if m:
        D, A, H = MFA[m.group(1)]
        pdfent(pid, name, 'Knob', 1, k, True, 'row %s of the MF-A table' % k,
               [['D', D], ['A', A], ['H', H], ['Shaft Dia.', '\u03c66.0 / \u03c66.4']], ' | '.join((k, D, A, H)))
        return True
    if k == 'APBB-22N':
        pdfent(pid, name, 'Push-button-switch', 7, 'APBB-22N', True,
               'code with photo on catalogue page 54; the page gives no specs', [])
        return True
    if k in ('GQ-19B', 'GQ-19F'):
        shape = 'Ball' if k == 'GQ-19B' else 'Flat'
        pdfent(pid, name, 'Daier-Metal-Switches', 17, k, True,
               'column %s of the 19mm table; NOTE rating 5A/250VAC on page, card says 3A' % k,
               metal('5A/250VAC', [['Diameter', '\u03a619mm'], ['The Front Shape', shape], ['The Crust Material', 'Stainless steel'],
                                   ['Terminal Type', 'Wiring terminal']], ip='IP68,IK10'))
        return True
    if k in ('GQ-19BS-10EM', 'GQ-19BS-10EM/S'):
        ex = k == 'GQ-19BS-10EM'
        pdfent(pid, name, 'Daier-Metal-Switches', 21, 'GQ19BS-10EM', ex,
               'column GQ19BS-10EM (ring LED, ball front)' if ex else
               'page has GQ19BS-10EM (ring illuminated) only; no /S variant, card /S has no light',
               metal('5A/250VAC', [['Diameter', '\u03a619mm'], ['The Front Shape', 'Ball'], ['Lamp type', 'Ring Illuminated(LED)'],
                                   ['Rated Voltage(Ue)', '6V/12V/24V/110V/220V'], ['Color', 'R G Y O B W'],
                                   ['The Crust Material', 'Stainless steel'], ['Terminal Type', 'Wiring terminal']]))
        return True
    if k == 'PBS-28B-2J':
        pdfent(pid, name, 'Daier-Metal-Switches', 19, 'PBS-28B-2/J', True,
               'column PBS-28B-2/J (pin terminal = solder, momentary); NOTE rating 5A/250VAC on page, card says 3A',
               metal('5A/250VAC', [['Diameter', '\u03a619mm'], ['The Front Shape', 'Flat'], ['Terminal Type', 'Pin Terminal(2x0.5mm)'],
                                   ['The Crust Material', 'Stainless steel / Copper plating']]))
        return True
    if k == 'LAS3-16F-11EM':
        pdfent(pid, name, 'Daier-Metal-Switches', 15, 'LAS3-16F-11E', True,
               'column LAS3-16F-11E, operation Momentary or Maintained; card suffix M = momentary (Daier ordering code)',
               metal('3A/250VAC', [['Diameter', '\u03a616mm'], ['The Front Shape', 'Flat'], ['Terminal Type', 'Pin Terminal(2x0.5mm)'],
                                   ['Color', 'R G Y O B W'], ['Rated Voltage(Ue)', '6V/12V/24V/110V/220V'],
                                   ['The Crust Material', 'Stainless steel']], contact='1NO1NC', op='Momentary / Maintained'))
        return True
    m = re.match(r'KN3B-(\d03|\d0\d)(A?)$', k)
    if m and k.startswith('KN3B'):
        n, a = m.group(1), m.group(2)
        fn = {'101': ('ON-OFF', 'SPST 2P'), '103': ('ON-OFF-ON', 'SPDT 3P'), '201': ('ON-OFF', 'DPST 4P'),
              '202': ('ON-ON', 'DPDT 6P'), '203': ('ON-OFF-ON', 'DPDT 6P')}[n]
        rating = '(A) 15A 125VAC; 10A 250VAC' if a else '10A 125VAC; 6A 250VAC'
        pdfent(pid, name, 'Toggle-switch', 7 if n == '101' else 8, k, True,
               'row KN3B-%s on catalogue page%s; %s' % (n, ' 14' if n == '101' else ' 15',
               'A = rating letter of the KN3 ordering code (page 11)' if a else 'code equal'),
               [['Function', fn[0]], ['Poles', fn[1]], ['Rating', rating], ['Terminal', 'Screw Terminal']] + KN3, 'KN3B-%s %s %s' % (n, fn[0], fn[1]))
        return True
    if k == 'KN3C-123AA':
        pdfent(pid, name, 'Toggle-switch', 6, 'KN3C-123', False,
               'KN3C-123 (ON)-OFF-(ON) with rating AA is SPDT 3P; card says 9pin: pin count contradicts',
               [['Function', '(ON)-OFF-(ON)'], ['Poles', 'SPDT 3P'], ['Rating', '(AA) 20A 125VAC; 15A 250VAC']] + KN3)
        return True
    if k == 'PBS-07':
        pdfent(pid, name, 'Push-button-switch', 4, 'PBS-07-112-P3', False,
               'only suffixed codes PBS-07-112-P3 (ON-OFF) and PBS-07-213-P34; card code has no suffix',
               [['Function', 'ON-OFF']], 'PBS-07-112-P3 ON-OFF')
        return True
    return False

COL = {'красн': 'red', 'зелён': 'green', 'зелен': 'green', 'жёлт': 'yellow', 'желт': 'yellow', 'син': 'blue',
       'бел': 'white', 'чёрн': 'black', 'черн': 'black', 'оранж': 'orange'}

def card_colour(name):
    if re.search(r'белый корпус', name):
        name = name.replace('белый корпус', '')
    m = re.findall(r'[,+]\s*(красн|зел[её]н|ж[её]лт|син|бел|ч[её]рн|оранж)\w*', name)
    return [COL[x] for x in m]

def page_colours(p, k):
    for a, b in p['specs']:
        if re.match(r'(button colou?r|light colou?r|colou?r|led colou?r)$', a.strip(), re.I):
            if a.lower().startswith('colo') and re.match(r'BH|DCK|SBH|WBH', k):
                continue
            return b.lower()
    return ''

for pid, upc, qty, name in cards:
    k = d.code(name)
    if not k:
        continue
    if from_pdf(pid, name, k):
        continue
    if k in SLUG:
        p = ps.get(SLUG[k]) if SLUG[k] else None
    else:
        r = d.find_re(k)
        hit = [x for x in ps.values() if r.search(x['title'])] or [x for x in ps.values() if r.search(x['text'])]
        p = hit[0] if hit else None
    if not p:
        continue
    r = d.find_re(k)
    specs, row = [], ''
    for a, b in p['specs']:
        if re.match(r'^[A-Z]{2,4}[- ]?\d', a.strip()) or re.match(r'^WPC-', a.strip()):
            if r.match(a.strip()):
                row = a.rstrip(' :\uff1a') + ': ' + b
        else:
            specs.append([a, b])
    exact, why, extra = True, '', {}
    own_title = bool(r.search(p['title']))
    why = 'code %s is the product title on the maker site' % k if own_title else \
          'code %s listed on the maker page "%s"' % (k, p['title'][:60])
    if row:
        why += '; variant row present'
    images, fam = p['images'], []
    if not own_title:
        key = re.sub(r'[^A-Z0-9]', '', k.upper())
        images = [u for u in p['images'] if key in re.sub(r'[^A-Z0-9]', '', u.rsplit('/', 1)[1].upper())]
        fam = [u for u in p['images'] if u not in images]
    if k.startswith('KFC-A06P'):
        why = 'page KFC-A06P-H, "How to order": P2/P3/P4 = pin count, H = 4.3-23mm; card %s fits' % k
    elif k == 'KFC-A06T-4.3':
        why = 'page KFC-A06T-H, stem height H=4.3-23mm'
    elif k in ('KFC-003C-4.3', 'KFC-004B-2.5'):
        why = 'page %s, stem height list includes card height; page Stem color Silver (card says black body, not stated)' % p['title']
    elif k == 'TST335-2.5':
        why = 'page TST335-H, H=1.8/2.5mm, SMD type'
    elif k == 'KFC-A06-4.3':
        exact, why = False, 'page KFC-A06-H (not SMD); the SMD version on the site is KFC-A06A-H, card says SMD'
    elif k == 'SBH5-9V':
        exact, why = False, 'page code SBH-9V differs from SBH5-9V'
    col, pc = card_colour(name), page_colours(p, k)
    if col:
        if pc:
            miss = [c for c in col if c not in pc and not (c in ('red', 'green') and 'red/green' in pc)]
            extra['colour_on_page'] = 'listed' if not miss else 'not_listed'
            if miss:
                exact = False
                why += '; card colour %s not in page colour list "%s"' % ('+'.join(miss), pc)
        else:
            generic = re.search(r'many color|multiple colou?r|offers multiple', p['features'], re.I)
            extra['colour_on_page'] = 'generic' if generic else 'not_stated'
            why += '; page does not name colours (%s)' % ('"many/multiple colors" statement' if generic else 'no statement')
    if k == 'KCD3-8-101':
        why += '; NOTE page rating 20A 125VAC/15A 250VAC, card says 6A'
    if k == 'DS8010':
        why += '; NOTE page rating 0-10A/5-30V, card says 5-48V'
    if k.startswith('SS-22'):
        why += '; NOTE page rating 10A 250VAC, card says 8A'
    if k.startswith('KW10'):
        why += '; NOTE web page rating 1A 250VAC/3A 125VAC, 2017 catalogue standard version says 1A 125VAC'
    if k == 'GQ22F-11M':
        why += '; card 4pin ON-(ON) matches row'
    e = {'name': name, 'url': p['url'], 'src': 'chinadaier.com', 'raw': p['raw'],
         'model_on_page': k if (own_title or row) else p['title'][:60], 'exact': exact, 'why': why, 'row': row,
         'specs': specs, 'kit': [], 'features': p['features'], 'images': images, 'ean': '', 'mpn': ''}
    if k.startswith('KFC-') or k.startswith('TST'):
        e['model_on_page'] = p['title'].split()[0]
    if fam:
        e['family_images'] = fam
    e.update(extra)
    out[pid] = e

# rows of the PDF cards that are stated exactly as sibling-only
pid = next((c[0] for c in cards if d.code(c[3]) == 'XB2-BC542'), None)
name = next(c[3] for c in cards if c[0] == pid)
pdfent(pid, name, 'Push-button-switch', 7, 'XB2-BC', False, 'catalogue shows series code XB2-BC only, not XB2-BC542', [])
# KW1-103-Z1A: web gallery with files named after the model
for c in cards:
    if d.code(c[3]) == 'KW1-103-Z1A' and c[0] in out:
        out[c[0]]['images'] = ps['micro-switch']['images']
        out[c[0]]['images_page'] = ps['micro-switch']['url']

for c in cards:
    e, k = out.get(c[0]), d.code(c[3])
    if e and k.startswith('KN-8'):
        e['family_images'] = ps['kn-8-white-dot-plastic-skirted-control-knob']['images']
    if e and k == 'PBS-28B-2J':
        e['images'] = [u for u in ps['anti-vandal-switch-19mm']['images'] if 'PBS-28B-2J' in u]
        e['images_page'] = ps['anti-vandal-switch-19mm']['url']
json.dump(out, open(B + '/facts/Daier_web.json', 'w'), ensure_ascii=False, indent=1)
ex = sum(e['exact'] for e in out.values())
pdfn = sum('pdf_page' in e for e in out.values())
print('cards', len(cards), 'found', len(out), 'exact', ex, 'not', len(out) - ex, 'none', len(cards) - len(out), 'pdf', pdfn)
print('exact with images', sum(e['exact'] and bool(e['images']) for e in out.values()),
      'exact with specs', sum(e['exact'] and bool(e['specs'] or e['row']) for e in out.values()))
old = json.load(open(B + '/facts/Daier.json'))
oe = {k for k, v in old.items() if v.get('exact')}
ids = [c[0] for c in cards]
print('rest already exact in Daier.json', sum(i in oe for i in ids))
print('new exact', sum(i in out and out[i]['exact'] and i not in oe for i in ids))
print('--not exact')
for i, e in out.items():
    if not e['exact']:
        print(i, e['name'][:45], '|', e['why'][-110:])
print('--none')
for c in cards:
    if c[0] not in out:
        print(c[0], c[3][:60], '| old', old.get(c[0], {}).get('exact'))
