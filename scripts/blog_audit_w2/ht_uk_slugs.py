"""Insert UK blog keyword redirects into .htaccess byte-wise, after the GoldStar anchor lines, keeping each anchor's EOL."""
import sys, shutil, time
path, bdir = sys.argv[1], sys.argv[2]
PAIRS = [
    ('yak-pereviryty-kotushku-zapaliuvannia-multymetromlishchi', 'yak-pereviryty-kotushku-zapaliuvannia-multymetrom'),
    ('yak-vybraty-shchup-dlia-ostsylohrafaostsyllohrafa', 'yak-vybraty-shchup-dlia-ostsylohrafa'),
    ('princip-roboti-nvertora', 'pryntsyp-roboty-invertora'),
    ('top-najkrashchih-nvertoriv', 'top-naikrashchykh-invertoriv'),
]
A1 = b'RedirectMatch 301 ^/uk/resyver-t2-goldstar-metallycheskyj-korpus/?$ /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
A2 = b'Redirect 301 /uk/resyver-t2-goldstar-metallycheskyj-korpus /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
data = open(path, 'rb').read()
for o, n in PAIRS:
    assert o.encode() not in data, o
lines = data.splitlines(keepends=True)
out, hit = [], {A1: 0, A2: 0}
for ln in lines:
    out.append(ln)
    body = ln.rstrip(b'\r\n'); eol = ln[len(body):]
    if body in hit:
        hit[body] += 1
        for o, n in PAIRS:
            new = ('RedirectMatch 301 ^/uk/%s/?$ /uk/%s' % (o, n)) if body == A1 else ('Redirect 301 /uk/%s /uk/%s' % (o, n))
            out.append(new.encode() + eol)
assert hit[A1] == 1 and hit[A2] == 1, hit
bak = '%s/htaccess_before_uk_blog_slugs_%s' % (bdir.rstrip('/'), time.strftime('%Y%m%d_%H%M%S'))
shutil.copy2(path, bak)
res = b''.join(out)
assert len(res) - len(data) == sum(len(x) for x in out) - sum(len(x) for x in lines)
open(path, 'wb').write(res)
print('backup', bak, 'added', len(out) - len(lines), 'lines')
