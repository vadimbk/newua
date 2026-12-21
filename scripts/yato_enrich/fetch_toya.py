#!/usr/bin/env python3
"""fetch_toya.py <dump.json> <out dir> [threads per exit] [limit]: toya24.pl product pages for all YATO cards through the squid exits of
blog_audit_w2/toya_fetch.py (owner's yes for the mass download 2026-12-21). A page is kept only when its Symbol equals our code; codes the
shop does not have go to miss.tsv. Restartable: finished and missing codes are skipped. Proxy values are never printed."""
import collections, html, json, os, queue, re, sys, threading, time, urllib.parse
from curl_cffi import requests
dump, out = sys.argv[1], sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 3; lim = int(sys.argv[4]) if len(sys.argv) > 4 else 0
os.makedirs(out, exist_ok=True); MISS = os.path.join(out, 'miss.tsv')
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
AUTH = re.search(r'(?m)^RPROXY1=.*?(?:://|=["\']?)([^:/@"\'=\s]+:[^@/]+)@', env).group(1)
EX = {str(p): 'http://%s@10.100.0.61:%d' % (AUTH, p) for p in (25602, 25601, 25608, 25606)}
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
def code(p):
    n = re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip()
    if re.fullmatch(r'\d{4,6}', n): return n  # VOREL, FLO, FALA, STHOR
    m = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z-]*)', p['upc']) or re.search(r'Y[TG]-(\d[\dA-Z-]*)', p['name'].get('2', ''))
    return re.sub(r'\s', '', m.group(0)) if m else re.sub(r'^\w?V-', '', p['upc'])
def symbol(h):
    m = re.search(r'(?s)dictionary__name_txt">\s*Symbol\s*</span>.*?dictionary__value_txt">(.*?)</span>', h); return txt(m.group(1)) if m else ''
done = {f[:-5] for f in os.listdir(out) if f.endswith('.html')} | ({l.split('\t')[0] for l in open(MISS)} if os.path.exists(MISS) else set())
codes = [c for c in dict.fromkeys(code(p) for p in json.load(open(dump)).values()) if c and c not in done]
if lim: codes = codes[::max(1, len(codes)//lim)][:lim]
q = queue.Queue(); [q.put((c, 0)) for c in codes]; st = collections.Counter(); lock = threading.Lock(); bad = collections.Counter(); t0 = time.time()
def run(n):
    s = requests.Session(impersonate='chrome', proxies={'http': EX[n], 'https': EX[n]})
    while bad[n] < 15:
        try: c, k = q.get_nowait()
        except queue.Empty: return
        try:
            r = s.get('https://toya24.pl/pl-PL/search?text=' + urllib.parse.quote(c), timeout=30)
            if r.status_code != 200: raise RuntimeError('HTTP %d' % r.status_code)
            h = r.text; links = []
            if symbol(h) != c and '/search' in str(r.url):
                links = [html.unescape(x) for x in dict.fromkeys(re.findall(r'href="([^"]*/products/[^"]*)"', h))][:3]
                for l in links:
                    r = s.get(urllib.parse.urljoin('https://toya24.pl/', l), timeout=30); h = r.text
                    if r.status_code == 200 and symbol(h) == c: break
            bad[n] = 0
            if symbol(h) == c:
                t = os.path.join(out, c + '.html'); open(t + '.part', 'w', encoding='utf-8').write('<!-- URL %s -->\n' % r.url + h); os.replace(t + '.part', t); st[n + ' ok'] += 1
            else:
                with lock: open(MISS, 'a').write('%s\t%s\t%s\n' % (c, symbol(h), r.url)); st['miss'] += 1
        except Exception as x:
            bad[n] += 1; st['%s %s' % (n, re.sub(r'\S*@\S*|\d+\.\d+\.\d+\.\d+\S*', '***', str(x))[:50])] += 1; time.sleep(3)
            if k < 4: q.put((c, k + 1))
            else: st['given up'] += 1
th = [threading.Thread(target=run, args=(n,)) for n in EX for _ in range(per)]; [t.start() for t in th]
while any(t.is_alive() for t in th):
    time.sleep(1)
    if int(time.time() - t0) % 60 == 0: print('%ds left %d %s' % (time.time() - t0, q.qsize(), dict(st)), flush=True)
print('DONE %ds, codes %d, left %d, %s' % (time.time() - t0, len(codes), q.qsize(), dict(st)))
