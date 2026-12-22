#!/usr/bin/env python3
"""facts.py <work dir> -> <work dir>/facts.json + stats on stdout.
Joins per card (dump_ls_0.json, plus dump_new.json of new.php: new products, flagged "new"): the ls card (names, texts, attributes), the supplier page (gi/gi_facts.json, minus the pages rejected
in page_check.tsv), the Prom feed offer (gi/feed.json) and the toptul.com pages of the article (toptul/toptul.json).
Read-only, no LLM. Stats: coverage, characteristics, kits, purpose, spec lines left in the old texts, value conflicts, photos, series."""
import html, json, os, re, sys, collections

W = sys.argv[1]
J = lambda p: json.load(open(os.path.join(W, p)))
dump, site, feed, tt = J('dump_ls_0.json'), J('gi/gi_facts.json')['cards'], J('gi/feed.json'), J('toptul/toptul.json')
if os.path.exists(os.path.join(W, 'dump_new.json')):
    dump.update(J('dump_new.json'))
here = os.path.dirname(os.path.abspath(__file__))
page_ok = {l.split('\t')[0]: l.split('\t')[1] == '1' for l in open(os.path.join(here, 'page_check.tsv')) if not l.startswith('#')}
K = lambda s: re.sub(r'[^A-Z0-9А-ЯІЇЄҐ]', '', s.upper().translate(str.maketrans('АСЕОКРХУВТНМЗ', 'ACEOKPXYBTHM3')))
fk = {K(c): c for c in feed}
tk = collections.defaultdict(set)
for c, fs in tt['index'].items():
    tk[K(c)] |= set(fs)


def plain(s):
    s = html.unescape(html.unescape(s or ''))
    s = re.sub(r'<(br|/p|/li|/h\d|/tr|/div)[^>]*>', '\n', s, flags=re.I)
    s = re.sub(r'</t[dh]>', ' | ', s, flags=re.I)
    return '\n'.join(re.sub(r'\s+', ' ', l).strip() for l in html.unescape(re.sub(r'<[^>]+>', ' ', s)).split('\n') if l.strip())


SPEC_LINE = re.compile(r'^[-•*✔ ]*([А-ЯЁІЇЄҐA-Z][^:|]{2,45}):\s*\S')
KITW = re.compile(r'комплект|в наборе|в набор|состав набора|в комплекте|комплектац', re.I)
USEW = re.compile(r'назначени|применени|предназначен', re.I)
NUM = lambda s: re.findall(r'\d+(?:[.,]\d+)?', s.replace(',', '.'))

out, st = {}, collections.Counter()
conf, old_only = [], collections.Counter()
for pid, c in dump.items():
    codes = [re.sub(r'^1?GI-', '', x.strip(), flags=re.I) for x in c['upc'].split(',') if re.match(r'^1?GI-', x.strip(), re.I)]
    f = {'status': c['status'], 'upc': c['upc'], 'brand': c['brand'], 'name': c['name'], 'codes': codes}
    if c.get('new'):
        f['new'] = 1
    s = site.get(pid)
    if s and page_ok.get(pid, True) and 'uk' in s:
        f['site'] = s
    fo = next((feed[fk[K(a)]][0] for a in codes if K(a) in fk), None)
    if fo:
        f['feed'] = fo
    pages = sorted({p for a in codes for p in tk.get(K(a), ())})
    if pages:
        f['toptul'] = [tt['pages'][p] for p in pages]
    # old attributes: ru rows by name
    ru_attr = {}
    for a in c['attrs']:
        if str(a[1]) == '2':
            ru_attr[a[2]] = a[3]
    f['old_attrs'] = c['attrs']
    f['old_desc'] = c['desc']
    out[pid] = f

    st['cards'] += 1
    st['src site'] += 'site' in f
    st['src feed'] += 'feed' in f
    st['src toptul.com'] += 'toptul' in f
    st['no source'] += not any(k in f for k in ('site', 'feed', 'toptul'))
    st['no source, enabled'] += not any(k in f for k in ('site', 'feed', 'toptul')) and c['status'] == '1'
    ch = f['site']['ru']['chars'] if 'site' in f and 'ru' in f['site'] else (f['site']['uk']['chars'] if 'site' in f else [])
    st['site chars > 0'] += bool(ch)
    st['old attrs = 0'] += not ru_attr
    st['old attrs = 0, site chars > 0'] += (not ru_attr) and bool(ch)
    st['site chars > old attrs'] += len(ch) > len(ru_attr)
    st['site chars rows'] += len(ch)
    st['old attr rows ru'] += len(ru_attr)
    names = {n for n, _ in ch}
    st['site: purpose row'] += any(USEW.search(n) for n in names)
    st['site: kit row in chars'] += any(KITW.search(n) for n in names)
    st['site: kit table'] += bool('site' in f and f['site']['uk']['kit'])
    st['old: purpose attr'] += any(USEW.search(n) for n in ru_attr)
    st['old: kit attr'] += any(KITW.search(n) for n in ru_attr)
    # conflicts: same RU name, different numbers
    for n, vals in ch:
        if n in ru_attr and NUM(' '.join(vals)) and NUM(ru_attr[n]) and NUM(' '.join(vals)) != NUM(ru_attr[n]):
            conf.append((pid, codes[0] if codes else '', n, ' / '.join(vals), ru_attr[n]))
    # old text spec lines whose name is neither a site char nor an old attribute
    t = plain(c['desc'].get('2', ''))
    st['old text has table'] += '|' in t
    lines = [m.group(1).strip() for l in t.split('\n') for m in [SPEC_LINE.match(l)] if m]
    st['old text spec lines'] += len(lines)
    st['old text has spec lines'] += bool(lines)
    for n in lines:
        if n not in names and n not in ru_attr:
            old_only[n] += 1
    st['old text < 100'] += len(t) < 100
    st['old text kit words'] += bool(KITW.search(t))
    # photos
    st['site photos'] += len(f['site']['uk']['photos']) if 'site' in f else 0
    st['feed photos'] += len(fo['pictures']) if fo else 0
    st['toptul.com photos'] += sum(len(p['photos']) for p in f.get('toptul', []))

# series: name without numbers, sizes and codes
ser = collections.Counter()
for f in out.values():
    n = html.unescape(f['name'].get('2', '')).lower()
    for a in f['codes']:
        n = n.replace(a.lower(), ' ')
    n = re.sub(r'\d+(?:[.,/x×*-]\d+)*\s*(мм|см|м|ед|шт|л|мл|кг|г|"|дюйм|nm|нм|bar|бар|в|вт|а)?\.?', ' ', n)
    ser[re.sub(r'\s+', ' ', re.sub(r'[^a-zа-яёіїєґ ]', ' ', n)).strip()] += 1
st['series (name without numbers)'] = len(ser)
st['series with 2+ cards'] = sum(1 for v in ser.values() if v > 1)
st['value conflicts site vs old attr'] = len(conf)
json.dump(out, open(os.path.join(W, 'facts.json'), 'w'), ensure_ascii=False)
with open(os.path.join(W, 'conflicts.tsv'), 'w') as g:
    g.write('pid\tcode\tattribute\tsupplier site\told card\n')
    for r in conf:
        g.write('\t'.join(r) + '\n')
with open(os.path.join(W, 'old_text_only_names.tsv'), 'w') as g:
    for n, v in old_only.most_common():
        g.write('%s\t%d\n' % (n, v))
for k, v in st.items():
    print('%-40s %s' % (k, v))
print('top names found only in old texts:', old_only.most_common(25))
