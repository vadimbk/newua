#!/usr/bin/env python3
"""blog_slug.py <site_root> <article_id> [--apply] - change a blog article's slug(s) (and optionally H1/meta) per SPEC below,
301 the old URLs in html/.htaccess, retarget existing rules that point at an old URL (no 2-hop chains), and relink
hrefs in other articles' descriptions. .htaccess: binary edit next to the GoldStar anchors, anchor EOL reused.
Backups go to <site_root>/save. 2026-12-19: 51 ("pitalnik" slang in H1/slug), 275 (UK slug "vibrati")."""
import sys, json, time, shutil, subprocess

ROOT, AID = sys.argv[1].rstrip('/'), int(sys.argv[2]); APPLY = '--apply' in sys.argv
HT, SAVE = ROOT + '/html/.htaccess', ROOT + '/save'
SPEC = {
 51: {'slug': {'2': 'remont-tsepi-pitaniya-protsessora-materinskoj-platy', '3': 'remont-kola-zhyvlennia-protsesora-materynskoi-platy'},
      'meta': {'2': [['Ремонт питальника процессора', 'Ремонт цепи питания процессора']],
               '3': [['Ремонт живильника процесора', 'Ремонт кола живлення процесора']]}},
 275: {'slug': {'3': 'yak-vybraty-akumuliator-dlia-invertora-z-12-na-220-volt'}, 'meta': {}},
}[AID]
PHP = r'''<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $id, $spec, $mode, $bdir] = [$argv[1], (int)$argv[2], json_decode($argv[3], true), $argv[4], $argv[5]];
$db = blog_db($cfg);
$old = []; $r = $db->query("select seo_url_id, language_id, keyword from oc_seo_url where query='blogarticle_id=$id'");
while ($x = $r->fetch_assoc()) $old[$x['language_id']] = $x;
$pairs = [];
foreach ($spec['slug'] as $l => $new) {
  if (!isset($old[$l])) { fwrite(STDERR, "no slug for lang $l\n"); exit(1); }
  if ($db->query("select count(*) c from oc_seo_url where keyword='" . $db->real_escape_string($new) . "'")->fetch_assoc()['c'] != 0) { fwrite(STDERR, "taken: $new\n"); exit(1); }
  $p = $l == 3 ? '/uk' : ''; $pairs[] = ["$p/{$old[$l]['keyword']}\"", "$p/$new\""]; }
$rows = []; $r = $db->query("select blogarticle_id, language_id, description from oc_oct_blogarticle_description");
while ($x = $r->fetch_assoc()) { $h = blog_render($x['description']); $n = $h;
  foreach ($pairs as [$o, $nn]) $n = str_replace($o, $nn, $n); if ($n !== $h) $rows[] = [$x, $n]; }
$meta = []; foreach ($spec['meta'] as $l => $reps) {
  $x = $db->query("select blogarticle_id, language_id, name, meta_title, meta_description from oc_oct_blogarticle_description where blogarticle_id=$id and language_id=$l")->fetch_assoc();
  $v = []; foreach (['name', 'meta_title', 'meta_description'] as $f) { $s = blog_render($x[$f]);
    foreach ($reps as [$o, $nn]) $s = str_replace($o, $nn, $s); $v[$f] = $s; }
  if ($v['name'] === blog_render($x['name'])) { fwrite(STDERR, "H1 unchanged for $l\n"); exit(1); }
  $meta[] = [$x, $v]; }
if ($mode === 'info') { echo json_encode(['old' => array_map(fn($x) => $x['keyword'], $old), 'relink' => array_map(fn($p) => $p[0]['blogarticle_id'] . '/' . $p[0]['language_id'], $rows),
  'meta' => array_map(fn($m) => $m[1], $meta)], JSON_UNESCAPED_UNICODE); exit(0); }
$b = "$bdir/blog_slug_{$id}_before_" . date('Ymd_His') . '.json';
file_put_contents($b, json_encode(['seo' => $old, 'relink' => array_map(fn($p) => $p[0], $rows), 'meta' => array_map(fn($m) => $m[0], $meta)], JSON_UNESCAPED_UNICODE)) or exit(1);
echo "backup: $b\n";
$u = $db->prepare("update oc_seo_url set keyword=? where seo_url_id=?");
foreach ($spec['slug'] as $l => $new) { $sid = (int)$old[$l]['seo_url_id']; $u->bind_param('si', $new, $sid); $u->execute(); if ($u->affected_rows !== 1) exit(1); }
$u = $db->prepare("update oc_oct_blogarticle_description set description=? where blogarticle_id=? and language_id=?");
foreach ($rows as [$x, $n]) { $v = blog_store($n); $i = (int)$x['blogarticle_id']; $l = (int)$x['language_id']; $u->bind_param('sii', $v, $i, $l); $u->execute(); if ($u->affected_rows !== 1) exit(1); }
$u = $db->prepare("update oc_oct_blogarticle_description set name=?, meta_title=?, meta_description=? where blogarticle_id=? and language_id=?");
foreach ($meta as [$x, $v]) { [$a, $t, $d] = [blog_store($v['name']), blog_store($v['meta_title']), blog_store($v['meta_description'])];
  $i = (int)$x['blogarticle_id']; $l = (int)$x['language_id']; $u->bind_param('sssii', $a, $t, $d, $i, $l); $u->execute(); if ($u->affected_rows !== 1) exit(1); }
echo "slugs " . count($spec['slug']) . ", relinked " . count($rows) . ", meta " . count($meta) . "\n";
'''
tmp = '/tmp/claude-33/-var-www-ls-radio-shop-com-ua/0618db27-7809-4a6a-ade9-9108f3520279/scratchpad/blog_slug.php'
open(tmp, 'w').write(PHP)
run = lambda mode: subprocess.run(['/usr/local/lsws/lsphp74/bin/php', tmp, ROOT + '/html/config.php', str(AID), json.dumps(SPEC), mode, SAVE], capture_output=True, text=True)
r = run('info')
if r.returncode: print(r.stderr); sys.exit(1)
info = json.loads(r.stdout); print('article', AID, 'old', info['old'], '| relink', info['relink']); [print('  meta', m) for m in info['meta']]
P = [('/uk' if l == '3' else '', info['old'][l], n) for l, n in SPEC['slug'].items()]

A1 = b'RedirectMatch 301 ^/uk/resyver-t2-goldstar-metallycheskyj-korpus/?$ /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
A2 = b'Redirect 301 /uk/resyver-t2-goldstar-metallycheskyj-korpus /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
data = open(HT, 'rb').read()
for p, o, n in P:
    assert (' %s/%s ' % (p, o)).encode() not in data and (' ^%s/%s/?$' % (p, o)).encode() not in data, 'already redirected: ' + o
lines = data.splitlines(keepends=True); out = []; hit = {A1: 0, A2: 0}
for ln in lines:
    body = ln.rstrip(b'\r\n'); eol = ln[len(body):]
    for p, o, n in P:
        for tail in (b'', b'?'):
            old_t = (' %s/%s' % (p, o)).encode() + tail
            for end in (b'', b' [R=301,L]'):
                if body.endswith(old_t + end):
                    body = body[:len(body) - len(old_t + end)] + (' %s/%s' % (p, n)).encode() + tail + end
                    print('retarget:', body.decode()[:120])
    out.append(body + eol)
    if body in hit:
        hit[body] += 1
        out.append(('# blog %d slug corrected (2026-12-19)' % AID).encode() + eol)
        for p, o, n in P:
            out.append((('RedirectMatch 301 ^%s/%s/?$ %s/%s' % (p, o, p, n)) if body == A1 else ('Redirect 301 %s/%s %s/%s' % (p, o, p, n))).encode() + eol)
assert hit[A1] == 1 and hit[A2] == 1, hit
print(HT, len(lines), '->', len(out))
if not APPLY:
    print('dry-run'); sys.exit(0)
r = run('apply'); print(r.stdout.strip())
if r.returncode: print(r.stderr); sys.exit(1)
bak = '%s/htaccess_before_blog_slug_%d_%s' % (SAVE, AID, time.strftime('%Y%m%d_%H%M%S'))
shutil.copy2(HT, bak); open(HT, 'wb').write(b''.join(out))
print('htaccess backup', bak, 'written')
