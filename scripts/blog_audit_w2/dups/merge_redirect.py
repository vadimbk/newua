#!/usr/bin/env python3
"""merge_redirect.py <site_root> <donor_id> <survivor_id> [--apply] - after a blog merge (2026-12-19):
disable the donor article (oc_oct_blogarticle.status=0), 301 its RU and UK URLs to the survivor in html/.htaccess,
and point links in other articles' descriptions from the donor URLs to the survivor URLs.
.htaccess has mixed CRLF/LF: binary edit next to the GoldStar anchors, reusing the anchor's EOL (as fix_wago_slugs.py).
Backups go to <site_root>/save. Write the survivor's merged text BEFORE running this (bf_write.sh / set_desc_one.php)."""
import sys, json, time, shutil, subprocess

ROOT, DONOR, SURV = sys.argv[1].rstrip('/'), int(sys.argv[2]), int(sys.argv[3])
APPLY = '--apply' in sys.argv
HT, SAVE = ROOT + '/html/.htaccess', ROOT + '/save'
PHP = r'''<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $donor, $surv, $mode, $bdir] = [$argv[1], (int)$argv[2], (int)$argv[3], $argv[4], $argv[5]];
$db = blog_db($cfg);
$slug = function ($id) use ($db) { $o = [];
  $r = $db->query("select language_id, keyword from oc_seo_url where query='blogarticle_id=$id'");
  while ($x = $r->fetch_assoc()) $o[$x['language_id']] = $x['keyword']; return $o; };
$d = $slug($donor); $s = $slug($surv);
if (count($d) != 2 || count($s) != 2) { fwrite(STDERR, "slugs missing\n"); exit(1); }
$st = $db->query("select status from oc_oct_blogarticle where blogarticle_id=$donor")->fetch_assoc()['status'];
$pairs = [["/{$d[2]}\"", "/{$s[2]}\""], ["/uk/{$d[3]}\"", "/uk/{$s[3]}\""]];
$rows = []; $r = $db->query("select blogarticle_id, language_id, description from oc_oct_blogarticle_description where blogarticle_id<>$donor");
while ($x = $r->fetch_assoc()) { $h = blog_render($x['description']); $n = $h;
  foreach ($pairs as [$o, $nn]) $n = str_replace($o, $nn, $n);
  if ($n !== $h) $rows[] = [$x, $n]; }
if ($mode === 'info') { echo json_encode(['donor' => $d, 'surv' => $s, 'status' => $st,
  'relink' => array_map(fn($p) => $p[0]['blogarticle_id'] . '/' . $p[0]['language_id'], $rows)]); exit(0); }
$b = "$bdir/blog_merge_{$donor}_into_{$surv}_before_" . date('Ymd_His') . '.json';
file_put_contents($b, json_encode(['status' => $st, 'relink' => array_map(fn($p) => $p[0], $rows)], JSON_UNESCAPED_UNICODE)) or exit(1);
echo "backup: $b\n";
$u = $db->prepare("update oc_oct_blogarticle_description set description=? where blogarticle_id=? and language_id=?");
foreach ($rows as [$x, $n]) { $v = blog_store($n); $i = (int)$x['blogarticle_id']; $l = (int)$x['language_id'];
  $u->bind_param('sii', $v, $i, $l); $u->execute(); if ($u->affected_rows !== 1) { fwrite(STDERR, "relink $i/$l failed\n"); exit(1); } }
$db->query("update oc_oct_blogarticle set status=0 where blogarticle_id=$donor");
echo "relinked " . count($rows) . ", donor $donor status 0\n";
'''
tmp = '/tmp/claude-33/-var-www-ls-radio-shop-com-ua/0618db27-7809-4a6a-ade9-9108f3520279/scratchpad/merge_redirect.php'
open(tmp, 'w').write(PHP)
run = lambda mode: subprocess.run(['/usr/local/lsws/lsphp74/bin/php', tmp, ROOT + '/html/config.php', str(DONOR), str(SURV), mode, SAVE],
                                  capture_output=True, text=True)
r = run('info')
if r.returncode: print(r.stderr); sys.exit(1)
info = json.loads(r.stdout); d, s = info['donor'], info['surv']
print('donor', DONOR, d, 'status', info['status'], '-> survivor', SURV, s, '| relink', info['relink'])

A1 = b'RedirectMatch 301 ^/uk/resyver-t2-goldstar-metallycheskyj-korpus/?$ /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
A2 = b'Redirect 301 /uk/resyver-t2-goldstar-metallycheskyj-korpus /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
P = [('', d['2'], s['2']), ('/uk', d['3'], s['3'])]
data = open(HT, 'rb').read()
for p, o, n in P:
    assert (' %s/%s ' % (p, o)).encode() not in data and (' ^%s/%s/?$' % (p, o)).encode() not in data, 'already redirected: ' + o
lines = data.splitlines(keepends=True); out = []; hit = {A1: 0, A2: 0}
for ln in lines:
    body = ln.rstrip(b'\r\n'); eol = ln[len(body):]
    # existing rules whose TARGET is a donor URL -> point them at the survivor (no 2-hop chains)
    for p, o, n in P:
        for tail in (b'', b'?'):
            old_t = (' %s/%s' % (p, o)).encode() + tail
            for end in (b'', b' [R=301,L]'):
                if body.endswith(old_t + end):
                    nb = body[:len(body) - len(old_t + end)] + (' %s/%s' % (p, n)).encode() + tail + end
                    print('retarget:', body.decode()[:110], '->', n); body = nb
    ln = body + eol
    out.append(ln)
    if body in hit:
        hit[body] += 1
        out.append(('# blog %d merged into %d (2026-12-19)' % (DONOR, SURV)).encode() + eol)
        for p, o, n in P:
            out.append((('RedirectMatch 301 ^%s/%s/?$ %s/%s' % (p, o, p, n)) if body == A1 else ('Redirect 301 %s/%s %s/%s' % (p, o, p, n))).encode() + eol)
assert hit[A1] == 1 and hit[A2] == 1, hit
print(HT, len(lines), '->', len(out))
if not APPLY:
    print('dry-run'); sys.exit(0)
r = run('apply'); print(r.stdout.strip())
if r.returncode: print(r.stderr); sys.exit(1)
bak = '%s/htaccess_before_blog_merge_%d_%s' % (SAVE, DONOR, time.strftime('%Y%m%d_%H%M%S'))
shutil.copy2(HT, bak); open(HT, 'wb').write(b''.join(out))
print('htaccess backup', bak, 'written')
