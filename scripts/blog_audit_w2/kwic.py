"""Keyword-in-context search over a text/html file: kwic.py <file> <width> <regex> [<regex>...]"""
import sys, re, html as H
t = open(sys.argv[1], encoding="utf-8", errors="ignore").read()
t = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t))))
w = int(sys.argv[2])
for p in sys.argv[3:]:
    ms = list(re.finditer(p, t))
    print("== /%s/ %d hits" % (p, len(ms)))
    for m in ms[:12]:
        print("  @%d: %s" % (m.start(), t[max(0, m.start()-w):m.end()+w]))
