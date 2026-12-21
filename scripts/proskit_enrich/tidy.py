#!/usr/bin/env python3
"""tidy.py: last clean-up of one attribute value: units, spaces, one spelling of the numbers; a Ukrainian value without own words is built from the Russian one."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from textspec import tsv, fix, low
B = '[\u0410-\u042f\u0430-\u044f\u0401\u0451\u0406\u0407\u0404\u0490\u0456\u0457\u0454\u0491]'
UN = {'\u043c\u043c', '\u0441\u043c', '\u043c', '\u0433', '\u043a\u0433', '\u0412', '\u0412\u0442', '\u0410', '\u043c\u0410', '\u043c\u043a\u0410', '\u0413\u0446', '\u043a\u0413\u0446', '\u041c\u0413\u0446', '\u041e\u043c', '\u043a\u041e\u043c', '\u041c\u041e\u043c', '\u043d\u0424', '\u043c\u043a\u0424', '\u043c\u0424', '\u0448\u0442', '\u043c\u043b', '\u043b\u043c', '\u041a', '\u0421', '\u043d\u043c', '\u0434\u0411', '\u0434\u0411\u043c', '\u043c\u0412', '\u043c\u0412\u0442', '\u0412\u043f', '\u043f'}
UNX = {'\u043c\u0438\u043d': '\u0445\u0432'}
DRV = [(re.compile(c[0]), c[1], c[2]) for c in tsv('drv_types.tsv')]
BYCODE = [(r'^SD-08\d-H\d', 'Hex'), (r'^SD-08\d-TRIY', 'Tri-Point'), (r'^SD-08\d-TRI', 'Tri-Wing'), (r'^SD-08\d-(?:PL|TS)', 'Pentalobe'), (r'^(?:SD-08\d|SD-8\d\d)-P\d', 'Phillips'), (r'^(?:SD-08\d|SD-8\d\d)-S\d', 'slotted'),
          (r'^(?:SD-08\d|SD-8\d\d|19400)-M\d', 'hex nut'), (r'^(?:SD-08\d|89400)-T\d+H', 'T10H'), (r'^(?:SD-08\d|89400)-T\d', 'Torx'), (r'^89400-TRI', 'Tri-Wing'), (r'^89400-H', 'Hex'), (r'^(?:9?SD-[2-7]\d+|894\d\d)A', 'slotted'), (r'^(?:9?SD-[2-7]\d+|894\d\d)B', 'Phillips')]
def bycode(slug):
    """type of a single screwdriver by the code of the model"""
    t = next((t for a, t in BYCODE if re.match(a, slug)), None); return drv(t) if t else None
def drv(s): return next(((r, u) for a, r, u in DRV if a.search(s)), None)
MM = '\u043c\u043c'
def common(s):
    s = s.replace('\u3001', ', ').replace('\uff0f', '/').replace('\u2026', '...').replace('\uff05', '%')
    s = re.sub(r'\s*[\u00d7\u0445X](?=\s*[\d\u00d8])(?<=[\d\u043c\s][\u00d7\u0445X])', ' x ', s) if re.search(r'\d\s*(?:' + MM + r'|\u0441\u043c)?\s*[\u00d7\u0445X]\s*[\d\u00d8]', s) else s
    s = re.sub(r'(?<=\d)x(?=\d)', ' x ', s); s = re.sub(r'(?<=\d)\s*,\s*(?=\d{1,2}(?!\d))(?<!\d, )', lambda m: '.' if m[0] == ',' else m[0], s) if not re.search(r'\d,\d+,\d', s) else s
    s = re.sub(r'(?<=\d)(' + MM + r'|\u0441\u043c|\u043a\u0433|\u0412\u0442|\u0412|\u0433)(?![\u0410-\u044f])', r' \1', s); s = re.sub(r'\bmm\b', MM, s); s = re.sub(r'(?<=\d) ?\u00b0 ?C', ' \u00b0C', s)
    s = re.sub(r'(?<=\d) ?~ ?(?=\d)', '~', s); s = re.sub(r'(?<=\d) ?\u00b1 ?(?=\d)', ' \u00b1', s); s = re.sub(r',\s*/\s*', ', ', s); s = re.sub(r'\s*//?\s+/\s*', ' / ', s); s = re.sub(r'\s+([,;:])', r'\1', s); s = re.sub(r'\s+', ' ', s)
    return s.strip(' ;,.')
def cut(s):
    m = re.fullmatch('(?:\u0434\u043e|\u0434\u0438\u0430\u043c\u0435\u0442\u0440\u043e\u043c \u0434\u043e|\u0434\u0456\u0430\u043c\u0435\u0442\u0440\u043e\u043c \u0434\u043e|\\|)?\\s*\u00d8?\\s*([\\d.]+)\\s*' + MM, s)
    return '\u0434\u043e \u00d8%s %s' % (m[1], MM) if m else s
def one(k, s):
    s = common(s)
    if k in ('copper', 'soft', 'hard'): s = cut(s)
    if k in ('oal', 'jaw'):
        m = re.fullmatch(r'[\d/.\s-]+"\s*\((\d+) ?' + MM + r'\)', s) or re.fullmatch(r'(\d+)(?: ' + MM + r')?\s*\([^)]*(?:"|\u0434\u044e\u0439\u043c)[^)]*\)', s); s = m[1] if m else s
    if k == 'weight': s = re.sub('^([\\d.]+) \u0433\u0440\u0430\u043c\u043c?$', r'\1', s)
    if k in ('hrc', 'hrc_edge', 'hrc_body'): s = re.sub(r'\s*(?<![A-Z])HR[CS]*S?(?![A-Z0-9])\s*', ' ', s); s = s.replace('\u00b0', ''); s = re.sub(r'(?<=\d)\s*\u00b1\s*', '\u00b1', s); s = re.sub(r'^HRC\s*', '', s); s = s.replace('HR30N55', 'HR30N 55')
    if k in ('dims', 'dims_in', 'dims_case'):
        if re.fullmatch('[\\d.x\\s\u0441\u043c]+', s) and '\u0441\u043c' in s: s = ' x '.join('%g' % (float(x) * 10) for x in re.findall(r'[\d.]+', s))
        elif re.fullmatch('[\\d.x\\s\u00d8' + MM + ']+', s): s = re.sub(r'\s*' + MM, '', s)
    if k == 'drv_size': s = re.sub(r'\s*x 72$|\s*x 50$', '', s); s = s + ' ' + MM if re.fullmatch(r'[\d.]+', s) else s; s = re.sub(r'^M ?([\d.]+?)(?:\.0)?$', r'M\1', s)
    if k == 'plug': s = {'\u0412': 'B', 'B-\u0442\u0438\u043f\u0430': 'B', 'B-\u0442\u0438\u043f\u0443': 'B'}.get(s, s)
    if k in ('use', 'strip'): s = re.sub(r'^AWG: ([\d,~ ]+?) / ([\d., ]+?) ?(' + MM + '\u00b2?)$', r'AWG \1 (\2 \3)', s)
    if k == 'pack' and s: s = s[0].lower() + s[1:]
    return re.sub(r'\s+', ' ', s).strip(' ;,')
def pair(k, r, u):
    r, u = one(k, r), one(k, u); w = re.findall(B + '+', r)
    if all(x in UN or x in UNX for x in w):
        for a, b in UNX.items(): r2 = re.sub('(?<!' + B + ')' + a + '(?!' + B + ')', b, r); u = r2
        if not w: u = r
    if k in ('copper', 'soft', 'hard') and r.startswith('\u0434\u043e \u00d8'): u = r
    return r, u
