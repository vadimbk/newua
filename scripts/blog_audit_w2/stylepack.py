"""strip/restore style attributes of non-img tags. strip: in out map.json; restore: in map.json out"""
import re, sys, json
mode, a, b = sys.argv[1:4]
if mode == 'strip':
    s = open(a, encoding='utf-8').read(); styles = []
    def f(m):
        if m.group(1) == 'img': return m.group(0)
        st = re.search(r' style="[^"]*"', m.group(0)); styles.append(st.group(0) if st else '')
        return m.group(0).replace(st.group(0), '') if st else m.group(0)
    out = re.sub(r'<(\w+)[^>]*>', f, s)
    open(b, 'w', encoding='utf-8').write(out); json.dump(styles, open(sys.argv[4], 'w'))
else:
    s = open(a, encoding='utf-8').read(); styles = json.load(open(sys.argv[4])); it = iter(styles); n = [0]
    def g(m):
        if m.group(1) == 'img': return m.group(0)
        st = next(it); n[0] += 1
        return m.group(0)[:-1] + st + '>' if st else m.group(0)
    out = re.sub(r'<(\w+)[^>]*>', g, s)
    assert n[0] == len(styles), (n[0], len(styles))
    open(b, 'w', encoding='utf-8').write(out)
