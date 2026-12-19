#!/usr/bin/env python3
"""fix_wago_slugs.py <site_root> [--apply] - WAGO cards (2026-12-19): new oc_seo_url keywords without the wrong
"0-8-4" / "na-1-provod" parts + 301 redirects from the old URLs in html/.htaccess.
.htaccess has mixed CRLF/LF: edited in binary mode, each new line reuses its anchor line's EOL.
Redirect lines go next to the GoldStar anchors (RedirectMatch block + Redirect block), as in ht_uk_slugs.py.
DB rows are updated through lsphp74 (mysqli, credentials from the site's config.php); backups go to <site_root>/save."""
import sys, os, time, shutil, subprocess, json

ROOT = sys.argv[1].rstrip('/'); APPLY = '--apply' in sys.argv
HT = ROOT + '/html/.htaccess'; SAVE = ROOT + '/save'
# seo_url_id: (language prefix, old keyword, new keyword)
S = {
 238172: ('', 'klemma-wago-2773-2401-prozrachnaya-na-1-provod-450v-32a-0-75-4-mm-awg-18-12', 'klemma-wago-2773-2401-prozrachnaya-na-2-provoda-450v-32a-0-75-4-mm-awg-18-12'),
 238173: ('/uk', 'klema-wago-2773-2401-prozora-na-1-provid-450v-32a-0-75-4-mm-awg-18-12', 'klema-wago-2773-2401-prozora-na-2-droty-450v-32a-0-75-4-mm-awg-18-12'),
 238178: ('', 'klemma-wago-222-412-seraya-s-rychagami-na-2-provoda-400v-32a-0-8-4-mm-awg-28-12', 'klemma-wago-222-412-seraya-s-rychagami-na-2-provoda-400v-32a-0-08-4-mm-awg-28-12'),
 238179: ('/uk', 'klema-wago-222-412-sira-z-vazhelyamy-na-2-droty-400v-32a-0-8-4-mm-awg-28-12', 'klema-wago-222-412-sira-z-vazhelyamy-na-2-droty-400v-32a-0-08-4-mm-awg-28-12'),
 238180: ('', 'klemma-wago-222-413-seraya-s-rychagami-na-3-provoda-400v-32a-0-8-4-mm-awg-28-12', 'klemma-wago-222-413-seraya-s-rychagami-na-3-provoda-400v-32a-0-08-4-mm-awg-28-12'),
 238181: ('/uk', 'klema-wago-222-413-sira-z-vazhelyamy-na-3-droty-400v-32a-0-8-4-mm-awg-28-12', 'klema-wago-222-413-sira-z-vazhelyamy-na-3-droty-400v-32a-0-08-4-mm-awg-28-12'),
 238182: ('', 'klemma-wago-222-415-seraya-s-rychagami-na-5-provodov-400v-32a-0-8-4-mm-awg-28-12', 'klemma-wago-222-415-seraya-s-rychagami-na-5-provodov-400v-32a-0-08-4-mm-awg-28-12'),
 238183: ('/uk', 'klema-wago-222-415-sira-z-vazhelyamy-na-5-drotiv-400v-32a-0-8-4-mm-awg-28-12', 'klema-wago-222-415-sira-z-vazhelyamy-na-5-drotiv-400v-32a-0-08-4-mm-awg-28-12'),
}
# second run (--set 221): 7816212 is WAGO 221-2411, inline 2-conductor connector (fix_221_and_sku.php)
S221 = {
 238168: ('', 'klemma-wago-221-prozrachnaya-s-rychagami-na-1-provod-450v-32a-0-2-4-mm-awg-18-14', 'klemma-wago-221-2411-prozrachnaya-prohodnaya-s-rychagami-na-2-provoda-450v-32a-0-2-4-mm-awg-18-14'),
 238169: ('/uk', 'klema-wago-221-prozora-z-vazhelyamy-na-1-provid-450v-32a-0-2-4-mm-awg-18-14', 'klema-wago-221-2411-prozora-prohidna-z-vazhelyamy-na-2-droty-450v-32a-0-2-4-mm-awg-18-14'),
}
# third run (--set ht2c340): HOEGERT tip set 7809683, "ot-1000-s" in the slug was garbage (cards/four/fix_four.php)
SHT = {
 238914: ('', 'nabor-zhal-dlya-besprovodnogo-payalnika-hoegert-ot-1000-s-ht2c340', 'nabor-zhal-dlya-besprovodnogo-payalnika-hoegert-ht2c315-3-sht-ht2c340'),
 238915: ('/uk', 'nabir-zhal-dlya-bezdrotovogo-payalnyka-hoegert-vid-1000-s-ht2c340', 'nabir-zhal-dlya-bezdrotovogo-payalnyka-hoegert-ht2c315-3-sht-ht2c340'),
}
# fourth run (--set 1219b): YiHUA 947-III 7793063 slug said 947-ii; Mechanic MCN-8 7793529 RU slug was a broken transliteration
S1219 = {
 194960: ('', 'payalnik-yihua-947-ii-s-podstavkoj-zhalom-900m-vyklyuchatelem-reg-t-220-480-gr-c-indikatorom-raboty-60w-220v', 'payalnik-yihua-947-iii-s-podstavkoj-zhalom-900m-vyklyuchatelem-reg-t-220-480-gr-c-indikatorom-raboty-60w-220v'),
 194961: ('/uk', 'payalnyk-yihua-947-ii-z-pidstavkoyu-zhalom-900m-vymykachem-reg-t-220-480-gr-c-indykatorom-roboty-60w-220v', 'payalnyk-yihua-947-iii-z-pidstavkoyu-zhalom-900m-vymykachem-reg-t-220-480-gr-c-indykatorom-roboty-60w-220v'),
 203820: ('', 'aktivator-v-dnovnik-payalnih-zhal-mechanic-mcn-8', 'aktivator-vosstanovitel-payalnyh-zhal-mechanic-mcn-8'),
}
_set = sys.argv[sys.argv.index('--set') + 1] if '--set' in sys.argv else ''
if _set == '221':
    S = S221
elif _set == 'ht2c340':
    S = SHT
elif _set == '1219b':
    S = S1219
A1 = b'RedirectMatch 301 ^/uk/resyver-t2-goldstar-metallycheskyj-korpus/?$ /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
A2 = b'Redirect 301 /uk/resyver-t2-goldstar-metallycheskyj-korpus /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus'
COMMENT = b'# WAGO 222/2773 product cards 2026-12-19: slugs corrected (0-8-4 -> 0-08-4, na-1 -> na-2)'
if S is S221:
    COMMENT = b'# WAGO 221-2411 product card 2026-12-19: slug corrected (was "221 ... na-1-provod")'
if S is S1219:
    COMMENT = b'# YiHUA 947-III and Mechanic MCN-8 product cards 2026-12-19: slugs corrected (947-ii -> 947-iii, v-dnovnik -> vosstanovitel)'
if S is SHT:
    COMMENT = b'# HOEGERT HT2C340 product card 2026-12-19: slug corrected (was "ot-1000-s")'

PHP = r'''<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]); $S = json_decode($argv[2], true); $apply = $argv[3] === '1';
$rows = [];
foreach ($S as $id => [$p, $o, $n]) {
  $x = $db->query("select * from oc_seo_url where seo_url_id=" . (int)$id)->fetch_assoc();
  if (!$x || $x['keyword'] !== $o) { fwrite(STDERR, "row $id is not the expected old keyword\n"); exit(1); }
  $e = $db->real_escape_string($n);
  if ($db->query("select count(*) c from oc_seo_url where keyword='$e'")->fetch_assoc()['c'] != 0) { fwrite(STDERR, "new keyword taken: $n\n"); exit(1); }
  $rows[] = $x;
}
echo count($rows), " seo_url rows ok\n";
if (!$apply) exit(0);
$b = $argv[4] . '/wago_seo_url_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($rows, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) or exit(1);
echo "backup: $b\n";
$s = $db->prepare("update oc_seo_url set keyword=? where seo_url_id=? and keyword=?");
foreach ($S as $id => [$p, $o, $n]) { $i = (int)$id; $s->bind_param('sis', $n, $i, $o); $s->execute();
  if ($s->affected_rows !== 1) { fwrite(STDERR, "update $id failed\n"); exit(1); } }
echo "seo_url written\n";
'''
tmp = '/tmp/claude-33/-var-www-ls-radio-shop-com-ua/0618db27-7809-4a6a-ade9-9108f3520279/scratchpad/wago_seo.php'
open(tmp, 'w').write(PHP)

# .htaccess: build new content first, so a bad anchor stops before the DB is touched
data = open(HT, 'rb').read()
for _, (p, o, n) in S.items():
    assert ('/%s' % o).encode() not in data, o
lines = data.splitlines(keepends=True); out = []; hit = {A1: 0, A2: 0}
for ln in lines:
    out.append(ln)
    body = ln.rstrip(b'\r\n'); eol = ln[len(body):]
    if body in hit:
        hit[body] += 1
        out.append(COMMENT + eol)
        for _, (p, o, n) in sorted(S.items()):
            if body == A1:
                out.append(('RedirectMatch 301 ^%s/%s/?$ %s/%s' % (p, o, p, n)).encode() + eol)
            else:
                out.append(('Redirect 301 %s/%s %s/%s' % (p, o, p, n)).encode() + eol)
assert hit[A1] == 1 and hit[A2] == 1, hit
print(HT, 'lines', len(lines), '->', len(out))

r = subprocess.run(['/usr/local/lsws/lsphp74/bin/php', tmp, ROOT + '/html/config.php', json.dumps({str(k): v for k, v in S.items()}),
                    '1' if APPLY else '0', SAVE], capture_output=True, text=True)
print(r.stdout.strip());
if r.returncode: print(r.stderr); sys.exit(1)
if not APPLY:
    print('dry-run'); sys.exit(0)
bak = '%s/htaccess_before_wago_slugs_%s' % (SAVE, time.strftime('%Y%m%d_%H%M%S'))
shutil.copy2(HT, bak)
open(HT, 'wb').write(b''.join(out))
print('htaccess backup', bak, 'written')
