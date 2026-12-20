#!/usr/bin/env python3
"""Check AI Studio answers tr/tr_raw_*.txt against their prompts and store good units in data/done.json.
Usage: accept.py [file...]; exit 3 when the answer ids do not match the prompt (foreign or cut answer: re-send the file)."""
import json, os, re, sys, glob, html, collections
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
PP = re.compile(r'<p id="u(\d+)">(.*?)</p>(?=\s*(?:<p id="u|$|```))', re.S)
TAG = re.compile(r'</?[a-zA-Z][^>]*>')
def norm(t):
    for a, b in ((0xAB, '"'), (0xBB, '"'), (0x201C, '"'), (0x201D, '"'), (0x201E, '"'), (0x2019, "'"), (0x02BC, "'"), (0x2018, "'"), (0x2014, '-'), (0x2013, '-'), (0x2011, '-'), (0xA0, ' ')): t = t.replace(chr(a), b)
    return t
nums = lambda t: collections.Counter(re.findall(r'\d+', html.unescape(TAG.sub(' ', t))))
lat = lambda t: collections.Counter(w.lower() for w in re.findall(r'[A-Za-z]{2,}', html.unescape(TAG.sub(' ', t))))
def check(src, t, d):
    e = []
    if [re.sub(r'\s+|/(?=>)', '', x).lower() for x in TAG.findall(src)] != [re.sub(r'\s+|/(?=>)', '', x).lower() for x in TAG.findall(t)]: e.append('tags')
    if nums(src) != nums(t): e.append('numbers')
    if lat(src) != lat(t): e.append('latin')
    p = html.unescape(TAG.sub(' ', t))
    if re.search('[ыэъё]' if d == 'uk' else '[іїєґ]', p, re.I): e.append('letters')
    a, b = len(TAG.sub('', src)), len(TAG.sub('', t))
    if not t.strip() or (a > 40 and not .7 < b / a < 1.45): e.append('length')
    return e
def main():
    U = {u['id']: u for u in json.load(open(D + '/data/units.json'))}
    dp, rp = D + '/data/done.json', D + '/data/reject.json'
    done = json.load(open(dp)) if os.path.exists(dp) else {}; rej = json.load(open(rp)) if os.path.exists(rp) else {}
    rc = 0
    for f in sys.argv[1:] or sorted(glob.glob(D + '/tr/tr_raw_*.txt')):
        src = f.replace('tr_raw_', 'tr_in_')
        want = [int(i) for i, _ in PP.findall(open(src, encoding='utf8').read().split('\n\n', 1)[1])]
        got = PP.findall(open(f, encoding='utf8').read()); ids = [int(i) for i, _ in got]
        if ids != want: print(os.path.basename(f), 'IDS MISMATCH want %d got %d' % (len(want), len(ids))); rc = 3; continue
        ok = 0
        for i, t in got:
            u = U[int(i)]; t = norm(re.sub(r'\s+', ' ', t).strip())
            s = u['text'] if u['kind'] == 'seg' else html.escape(u['text'], quote=False)
            e = check(norm(s), t, u['dir'])
            if e: rej[i] = {'err': e, 'src': s, 'out': t, 'dir': u['dir']}
            else: done[i] = t; rej.pop(i, None); ok += 1
        print(os.path.basename(f), 'ok', ok, 'of', len(got))
    json.dump(done, open(dp, 'w'), ensure_ascii=False); json.dump(rej, open(rp, 'w'), ensure_ascii=False, indent=1)
    print('done', len(done), 'rejected', len(rej)); sys.exit(rc)
if __name__ == '__main__': main()
