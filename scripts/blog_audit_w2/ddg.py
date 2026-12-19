import sys, re, html as H, urllib.parse as U
from curl_cffi import requests
q = sys.argv[1]
r = requests.post("https://html.duckduckgo.com/html/", data={"q": q}, impersonate="edge", timeout=30)
pat = r'class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>'
for m in list(re.finditer(pat, r.text, re.S))[:8]:
    u = m.group(1); u = U.parse_qs(U.urlparse(u).query).get("uddg", [u])[0]
    print(u); print("   ", re.sub(r"<[^>]+>", "", H.unescape(m.group(3)))[:220])
print("status", r.status_code)
