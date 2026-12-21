#!/usr/bin/env python3
"""classify.py <dir>: how well the present description covers the maker's rows. Writes class.json: pid -> [class, covered, rows, old_rows]."""
import json, re, sys, collections
D = sys.argv[1]; F = json.load(open(f'{D}/facts.json')); C = json.load(open(f'{D}/cards_ls.json'))
def plain(t):
    t = re.sub(r'</(td|th)>\s*<(td|th)[^>]*>', ': ', t); t = re.sub(r'<(br|/p|/li|/tr|/h\d|li|tr)[^>]*>', '\n', t); t = re.sub(r'<[^>]+>', '', t)
    import html; t = html.unescape(html.unescape(t)).replace('\xa0', ' ').replace(',', '.'); return re.sub(r'(?<=\d) (?=\d{3}\b)', '', t)
def nums(s): return [float(x) for x in re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d{3}\b)', '', s))]
def covered(row, onums):
    """numbers of the maker's value, also in the neighbour unit prefix, are in the old text"""
    n = [x for x in nums(row[1]) if x]
    if not n: return None
    hit = sum(1 for x in n if any(abs(x * k - y) < 1e-6 * max(1, y) for k in (1, 1000, .001, 10, .1) for y in onums))
    return hit / len(n) >= .6
R = {}; c = collections.Counter()
for pid, f in F.items():
    t = plain(C[pid]['d']['2']['description']); on = set(nums(t)); old = sum(1 for l in t.split('\n') if re.search(r'\w', l) and len(l) < 300 and nums(l))
    v = [covered(r, on) for r in f['rows'] if not re.search('product size|°F|accessor|weight', r[0])]; v = [x for x in v if x is not None]
    share = sum(v) / len(v) if v else 0; n = len(t.strip())
    miss = [i for i, r in enumerate(f['rows']) if '\u00b0F' not in r[1] and covered(r, on) is False]
    k = 'replace' if n < 1300 and ((n < 500 and share < .8) or old < 4 or (share < .5 and old < len(v))) else ('keep' if len(miss) < 2 else 'append')
    R[pid] = [k, sum(v), len(v), old, n, miss]; c[k] += 1
json.dump(R, open(f'{D}/class.json', 'w')); print(c)
