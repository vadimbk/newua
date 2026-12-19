<?php
// apply_dict_update.php <config.php> <backup_dir> <gi_dict_update.tsv> [--apply]
// GI dictionary corrected after the AI Studio check (2026-12-19): UK rows whose text is the old translation of the card's RU text
// get the new translation. TSV: ru, old_uk, new_uk. Stored the admin way (oc()).
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/import_common.php';
[$cfg, $bdir, $tsv] = [$argv[1], $argv[2], $argv[3]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $d = fn($s) => trim(str_replace(["\t", "\n", "\r"], ' ', html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8')));
$M = []; foreach (array_slice(file($tsv, FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) === 3) $M[$c[0]] = [$c[1], $c[2]]; }
$r = $db->query("select u.product_id, u.attribute_id, u.text ut, r.text rt from oc_product_attribute u join oc_product_attribute r on r.product_id=u.product_id and r.attribute_id=u.attribute_id and r.language_id=2 where u.language_id=3");
$ops = [];
while ($x = $r->fetch_assoc()) { $ru = $d($x['rt']); if (!isset($M[$ru])) continue; [$o, $n] = $M[$ru];
  if (mb_strtolower($d($x['ut'])) !== mb_strtolower($o)) continue;
  $f = mb_substr($d($x['ut']), 0, 1); $n = (mb_strtoupper($f) === $f ? mb_strtoupper(mb_substr($n, 0, 1)) : mb_strtolower(mb_substr($n, 0, 1))) . mb_substr($n, 1);
  $ops[] = [(int)$x['product_id'], (int)$x['attribute_id'], $x['ut'], $n]; }
echo count($ops), " rows\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/attr_dict_update_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($ops, JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b\n";
$s = $db->prepare("update oc_product_attribute set text=? where product_id=? and attribute_id=? and language_id=3");
foreach ($ops as [$p, $a, , $n]) { $t = oc($n); $s->bind_param('sii', $t, $p, $a); $s->execute(); }
echo "written\n";
