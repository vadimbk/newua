"""lost_text.py <facts.json> <now.json> <out.tsv>: parameters of the old texts (RU, facts.json old_desc) whose numbers are nowhere on the
card now (name, text and attribute values of now_state.php). Formats: "Name: value" on one line, "Name:" and the value on the next line,
two-cell table rows. Run after every write: a row here was dropped from the text and not written as an attribute, unless a supplier
row of the same meaning replaced it (column "same name": the card has an attribute of that name)."""
import json, re, html, sys, collections
F = json.load(open(sys.argv[1])); N = json.load(open(sys.argv[2]))

def low(s): return re.sub(r'\s+', ' ', s.lower().replace('ё', 'е')).strip(' :')


def clean(s): return re.sub(r'\s+', ' ', html.unescape(s).replace('\xa0', ' ')).strip()

def pairs(desc):
    s = html.unescape(html.unescape(desc or '')); out = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S | re.I):
        c = [x for x in (clean(re.sub(r'<[^>]+>', ' ', x)) for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S | re.I)) if x]
        if len(c) == 2 and len(c[0]) <= 60: out.append((c[0].rstrip(':'), c[1], 'table'))
    s = re.sub(r'<table.*?</table>', ' ', s, flags=re.S | re.I)
    L = [t for t in (clean(re.sub(r'<[^>]+>', ' ', l)) for l in re.split(r'<br\s*/?>|</p>|</li>|</div>|</h\d>|\n', s, flags=re.I)) if t]
    i = 0
    while i < len(L):
        t = L[i]
        m = re.match(r'^[-•*✔ ]*([А-ЯЁІЇЄҐA-Z][^:]{1,50}):\s*(\S.{0,120})$', t)
        if m and not re.search(r'[.!?]\s', m.group(2)): out.append((m.group(1), m.group(2), 'line'))
        elif re.match(r'^[-•*✔ ]*[А-ЯЁІЇЄҐA-Z][^:]{1,50}:$', t) and i + 1 < len(L) and not L[i + 1].endswith(':') and len(L[i + 1]) <= 120:
            out.append((t.rstrip(':').lstrip('-•*✔ '), L[i + 1], 'split')); i += 1
        i += 1
    return out

def nums(s): return [re.sub(r'\.0+$|(\.\d*?)0+$', r'\1', x.replace(',', '.')) for x in re.findall(r'\d+(?:[.,]\d+)?', s)]

res = []; cards = collections.Counter(); kinds = collections.Counter()
for pid, c in F.items():
    if pid not in N: continue
    n = N[pid]; n_attrs = n['attrs']
    body = clean(re.sub(r'<[^>]+>', ' ', n['name'] + ' ' + html.unescape(n['desc']) + ' ' + ' '.join(v for _, v in n['attrs'])))
    have = set(nums(body))
    for name, val, k in pairs(c['old_desc'].get('2')):
        v = nums(val)
        if not v: continue
        miss = [x for x in v if x not in have]
        if miss:
            same = any(low(n) == low(name) or low(n).split(',')[0] == low(name).split(',')[0] for n, _ in n_attrs)
            res.append((pid, c['upc'], c['brand'], k, name, val, ' '.join(miss), 'same name' if same else 'LOST'))
            cards[pid] += 1; kinds[k] += 1
with open(sys.argv[3], 'w') as o:
    for r in res: o.write('\t'.join(map(str, r)) + '\n')
print('rows', len(res), 'cards', len(cards), dict(kinds))
print('LOST (no attribute of that name):', sum(r[7] == 'LOST' for r in res), 'rows on', len({r[0] for r in res if r[7] == 'LOST'}), 'cards')
