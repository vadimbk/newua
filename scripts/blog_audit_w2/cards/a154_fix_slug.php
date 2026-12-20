<?php
// Article 154, owner decision 2026-12-20: RU slug of paste Mechanic BS458-B30 20 g (901768) named the B80 60 g pack -> b30-20-gr + 301 from the old URL.
// Usage: lsphp74 a154_fix_slug.php <site root> <backup_dir> [--apply]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$root, $bdir] = [rtrim($argv[1], '/'), $argv[2]]; $apply = in_array('--apply', $argv, true);
$db = blog_db("$root/html/config.php");
$old = 'pasta-bga-legkoplavkaya-mechanic-bs458-b80-60-gr-sn-42-bi-58'; $new = 'pasta-bga-legkoplavkaya-mechanic-bs458-b30-20-gr-sn-42-bi-58';
$rows = $db->query("select * from oc_seo_url where query='product_id=901768' and language_id=2")->fetch_all(MYSQLI_ASSOC);
if (count($rows) !== 1 || $rows[0]['keyword'] !== $old) { fwrite(STDERR, 'unexpected ' . json_encode($rows) . "\n"); exit(1); }
if ($db->query("select count(*) c from oc_seo_url where keyword='$new'")->fetch_assoc()['c'] != 0) { fwrite(STDERR, "new slug exists\n"); exit(1); }
if ($db->query("select count(*) c from oc_seo_url where keyword='$old'")->fetch_assoc()['c'] != 1) { fwrite(STDERR, "old slug shared\n"); exit(1); }
$q = $db->query("select concat('article ',blogarticle_id,'/',language_id) x from oc_oct_blogarticle_description where description like '%$old%' union all select concat('product ',product_id,'/',language_id) from oc_product_description where description like '%$old%'");
while ($x = $q->fetch_row()) echo "old slug used in: $x[0]\n";
$ht = "$root/html/.htaccess"; $h = file_get_contents($ht); $size = strlen($h);
$anchor = 'RedirectMatch 301 ^/uk/resyver-t2-goldstar-metallycheskyj-korpus/?$ /uk/resyver-t2-goldstar-gs8855hd-metalevyj-korpus';
if (substr_count($h, $anchor) !== 1) { fwrite(STDERR, "anchor\n"); exit(1); }
if (strpos($h, $old) !== false) { fwrite(STDERR, "redirect exists\n"); exit(1); }
$p = strpos($h, $anchor) + strlen($anchor); $eol = substr($h, $p, 2) === "\r\n" ? "\r\n" : "\n";
$line = "RedirectMatch 301 ^/$old/?$ /$new";
echo "ok, eol " . json_encode($eol) . ", add: $line\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$t = date('Ymd_His') . '_' . basename($root);
file_put_contents("$bdir/a154_slug_before_$t.json", json_encode($rows, JSON_UNESCAPED_UNICODE)) or exit(1);
copy($ht, "$bdir/a154_htaccess_before_$t") or exit(1);
$s = $db->prepare("update oc_seo_url set keyword=? where query='product_id=901768' and language_id=2 and keyword=?"); $s->bind_param('ss', $new, $old); $s->execute();
if ($s->affected_rows !== 1) { fwrite(STDERR, "seo affected {$s->affected_rows}\n"); exit(1); }
$n = substr($h, 0, $p) . $eol . $line . substr($h, $p);
if (file_put_contents($ht, $n) !== strlen($n) || strlen($n) !== $size + strlen($eol . $line)) { fwrite(STDERR, "htaccess write\n"); exit(1); }
echo "written\n";
