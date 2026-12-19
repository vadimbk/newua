<?php
// Applies reviewed fixes to UK attribute values (language 3). <fix.tsv>: old TAB new TAB ru. A row changes only
// when its decoded text equals old and, if ru is not empty, the RU row (language 2) of the same product and
// attribute equals ru - the fix was judged against that RU text ("6 г" -> "6 год" only where RU says "6 ч").
// Stored the admin way (oc()). JSON backup before updates, each update guarded by the old value.
// Usage: php apply_attr.php <config.php> <backup_dir> <fix.tsv> [--apply]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/import_common.php';
[$cfg, $bdir, $tsv] = [$argv[1], rtrim($argv[2], '/'), $argv[3]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $d = fn($s) => trim(html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8'));
$M = []; foreach (array_slice(file($tsv, FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) >= 2 && $c[0] !== $c[1]) $M[$c[0]] = [$c[1], $c[2] ?? '']; }
$r = $db->query("select u.product_id, u.attribute_id, u.text, r.text from oc_product_attribute u left join oc_product_attribute r on r.product_id=u.product_id and r.attribute_id=u.attribute_id and r.language_id=2 where u.language_id=3 and u.text<>''");
$ops = []; $hit = []; $miss = [];
while ($x = $r->fetch_row()) { $t = $d($x[2]); if (!isset($M[$t])) continue; [$n, $ru] = $M[$t];
  if ($ru !== '' && $d($x[3]) !== $ru) { $miss[$t] = ($miss[$t] ?? 0) + 1; continue; }
  $ops[] = [(int)$x[0], (int)$x[1], $x[2], $n]; $hit[$t] = ($hit[$t] ?? 0) + 1; }
echo "fixes " . count($M) . ", used " . count($hit) . ", rows " . count($ops) . ", rows skipped (other RU) " . array_sum($miss) . "\n";
foreach ($miss as $t => $k) echo "  other RU x$k: $t\n";
foreach (array_diff_key($M, $hit, $miss) as $t => $_) echo "  unused: $t\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$stamp = date('Ymd_His'); $bf = "$bdir/uk_attr_mt_before_$stamp.json";
if (file_put_contents($bf, json_encode(array_map(fn($o) => ['product_id' => $o[0], 'attribute_id' => $o[1], 'language_id' => 3, 'text' => $o[2]], $ops), JSON_UNESCAPED_UNICODE)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bf\n";
$s = $db->prepare("update oc_product_attribute set text=? where product_id=? and attribute_id=? and language_id=3 and text=?");
$done = 0;
foreach ($ops as [$p, $a, $old, $n]) { $t = oc($n); $s->bind_param('siis', $t, $p, $a, $old); $s->execute(); if ($s->affected_rows !== 1) { fwrite(STDERR, "$p/$a affected {$s->affected_rows} after $done\n"); exit(1); } $done++; }
file_put_contents("$bdir/uk_attr_mt_products_$stamp.txt", implode("\n", array_unique(array_column($ops, 0))) . "\n");
echo "written: $done rows\n";
