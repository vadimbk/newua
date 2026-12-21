"""Manufacturer specs of YATO/VOREL/FLO... articles from toya24.pl (the official TOYA shop yato.com redirects to).
Usage: python3 -I toya_specs.py <out dir> <code> [<code> ...]   -> <out dir>/<code>.json {url, title, params:[[name, [values]]], tech:[li]}
One request every 2 s; pages are cached in <out dir>/<code>.html. Read-only, nothing is written to the shop."""
import html, json, os, re, sys, time, urllib.parse, urllib.request

def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.geturl(), r.read().decode('utf-8', 'replace')

def txt(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()

def parse(h):
    params = []
    for m in re.finditer(r'dictionary__name_txt">(.*?)</span>(.*?)(?=dictionary__name_txt|</section>|$)', h, re.S):
        vals = [txt(v) for v in re.findall(r'dictionary__value_txt">(.*?)</span>', m.group(2), re.S)]
        params.append([txt(m.group(1)), vals])
    tech = []
    t = re.search(r'Dane techniczne:</div>(.*?)</ul>', h, re.S)
    if t: tech = [txt(x) for x in re.findall(r'<li>(.*?)</li>', t.group(1), re.S)]
    title = re.search(r'<title>(.*?)</title>', h, re.S)
    return params, tech, txt(title.group(1)) if title else ''

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for code in sys.argv[2:]:
    f = os.path.join(out, code + '.json')
    if os.path.exists(f): continue
    url, h = fetch('https://toya24.pl/pl-PL/search?text=' + urllib.parse.quote(code))
    open(os.path.join(out, code + '.html'), 'w').write(h)
    params, tech, title = parse(h)
    if code.lower() not in title.lower(): params, tech = [], []   # search did not land on this article
    json.dump({'url': url, 'title': title, 'params': params, 'tech': tech}, open(f, 'w'), ensure_ascii=False)
    print(code, len(params), len(tech), title[:80], flush=True)
    time.sleep(2)
