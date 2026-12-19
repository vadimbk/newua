#!/usr/bin/env python3
"""Aggregate vw1/b_*.txt: per finding the three model verdicts, majority, totals; write vw1/result.tsv."""
import os, re, json, glob, collections
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vw1")
items = {i["n"]: i for i in json.load(open(os.path.join(D, "findings.json"), encoding="utf-8"))}
V = {"ПОДТВЕРЖДАЮ": "yes", "ЧАСТИЧНО": "part", "НЕ ПОДТВЕРЖДАЮ": "no"}
votes = collections.defaultdict(dict)
for fn in sorted(glob.glob(os.path.join(D, "b_*.txt"))):
    for block in open(fn, encoding="utf-8").read().split("=" * 60)[1:]:
        m = re.match(r'\s*\[(\w+)', block)
        if not m:
            continue
        model = m.group(1)
        for n, v, why in re.findall(r'^\s*(\d+)\s*\|\s*(НЕ ПОДТВЕРЖДАЮ|ПОДТВЕРЖДАЮ|ЧАСТИЧНО)\s*\|\s*(.*)$', block, re.M):
            if int(n) in items:
                votes[int(n)][model] = (V[v], why.strip())


def major(vs):
    c = collections.Counter(v for v, _ in vs.values())
    if not vs:
        return "none"
    if c["yes"] >= 2:
        return "yes"
    if c["no"] >= 2:
        return "no"
    if c["yes"] + c["part"] >= 2:
        return "part"
    return "split"


tot = collections.Counter(); art = collections.defaultdict(collections.Counter)
with open(os.path.join(D, "result.tsv"), "w", encoding="utf-8") as fh:
    fh.write("n\tid\tviews\timp\tmajority\tvotes\tquote\terror\treasons\n")
    for n, i in sorted(items.items()):
        vs = votes.get(n, {}); mj = major(vs); tot[mj] += 1; art[i["id"]][mj] += 1
        fh.write("\t".join(map(str, [n, i["id"], i["views"], i["imp"], mj, ",".join("%s:%s" % (k, v[0]) for k, v in vs.items()),
                                     i["quote"][:200], i["error"][:200], " || ".join("%s: %s" % (k, v[1]) for k, v in vs.items())])) + "\n")
print("findings:", len(items), dict(tot))
print("models answered per finding:", collections.Counter(len(votes.get(n, {})) for n in items))
conf = sorted(((items_v, a) for a, c in art.items() if c["yes"] for items_v in [max(i["views"] for i in items.values() if i["id"] == a)]), reverse=True)
print("articles with >=1 confirmed:", len(conf))
print("articles with only partial:", sum(1 for a, c in art.items() if not c["yes"] and c["part"]))
print("articles all rejected:", sum(1 for a, c in art.items() if not c["yes"] and not c["part"]))
print("confirmed by views:", [a for _, a in conf])
