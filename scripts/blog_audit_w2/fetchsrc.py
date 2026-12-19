"""Fetch a page with curl_cffi (browser impersonation), save raw body, print status and regex hits in visible text."""
import sys, re, hashlib, html as H
from curl_cffi import requests
url, out = sys.argv[1], sys.argv[2]
pats = sys.argv[3:]
import os
px = None
if os.environ.get("UA"):  # UA=1 -> Ukrainian proxy RPROXY_UA from the project .env
    px = [l.split("=", 1)[1].strip() for l in open("/var/www/ls.radio-shop.com.ua/.env") if l.startswith("RPROXY_UA=")][0]
r = requests.get(url, impersonate=os.environ.get("IMP", "chrome"), timeout=int(os.environ.get("TO", "60")), allow_redirects=True, proxies={"http": px, "https": px} if px else None)
open(out, "wb").write(r.content)
t = r.text
vis = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t))))
print(r.status_code, r.url, len(r.content), "bytes")
for p in pats:
    hits = [vis[max(0, m.start()-90):m.end()+90] for m in re.finditer(p, vis)][:4]
    raw = [t[max(0, m.start()-90):m.end()+90] for m in re.finditer(p, t)][:2] if not hits else []
    print("  /%s/ visible:%d" % (p, len(hits)), *(["    V: " + h for h in hits] + ["    RAW: " + h.replace("\n", " ") for h in raw]), sep="\n")
