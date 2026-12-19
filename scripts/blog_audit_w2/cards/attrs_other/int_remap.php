<?php
// int_remap.php <config.php> <backup_dir> [--apply]
// Intertool cards (mostly absent from the feed, so rebuild_int.php does not touch them), 2026-12-19: RU rows on group-8
// attributes whose RU name is Ukrainian (X, e.g. "Об'єм, Куб.м") move to the twin attribute T with a Russian RU name and the
// same UK name ("Объем, куб.м" / "Об'єм, куб.м"). Per card: T's RU text = X's text unless T already has one; T's UK text = X's
// text unless T already has one; X's rows are removed. The (Ukrainian) RU texts are translated afterwards by apply_text_fix.php.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $d = fn($s) => html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8');
$k = fn($s) => preg_replace('/[\s,.:;()\/\'"-]+/u', '', mb_strtolower($d($s)));
$ukr = fn($s) => (bool)preg_match("/[іїєґІЇЄҐ']/u", $d($s));
$N = []; $r = $db->query("select d.attribute_id, d.language_id, d.name from oc_attribute_description d join oc_attribute a on a.attribute_id=d.attribute_id where a.attribute_group_id=8");
while ($x = $r->fetch_assoc()) $N[(int)$x['attribute_id']][(int)$x['language_id']] = $d($x['name']);
$byUk = []; foreach ($N as $a => $v) if (isset($v[2], $v[3]) && $v[2] !== '' && !$ukr($v[2]) && $v[3] !== '') $byUk[$k($v[3])][] = $a;
$X = []; foreach ($N as $a => $v) if (isset($v[2]) && $ukr($v[2]) && isset($byUk[$k($v[2])])) $X[$a] = $byUk[$k($v[2])];
$r = $db->query("select pa.product_id, pa.attribute_id, pa.language_id, pa.text from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id and pa.language_id in (2,3) where p.upc like 'INT-%' and pa.product_id in (select product_id from oc_product_attribute where attribute_id in (" . implode(',', array_keys($X) ?: [0]) . "))");
$P = []; while ($x = $r->fetch_assoc()) $P[(int)$x['product_id']][(int)$x['attribute_id']][(int)$x['language_id']] = $x['text'];
$ops = []; $st = ['cards' => 0, 'rows_moved' => 0, 'ru_set' => 0, 'uk_set' => 0];
foreach ($P as $id => $A) { $touched = false;
  foreach ($A as $a => $v) { if (!isset($X[$a])) continue; $t = trim($v[2] ?? ''); if ($t === '') { $ops[] = ['del', $id, $a]; continue; }
    $tw = $X[$a]; $T = $tw[0]; foreach ($tw as $c) if (isset($A[$c])) { $T = $c; break; }
    if (trim($A[$T][2] ?? '') === '') { $ops[] = ['set', $id, $T, 2, $v[2]]; $st['ru_set']++; $A[$T][2] = $v[2]; }
    if (trim($A[$T][3] ?? '') === '') { $ops[] = ['set', $id, $T, 3, $v[2]]; $st['uk_set']++; $A[$T][3] = $v[2]; }
    $ops[] = ['del', $id, $a]; $st['rows_moved']++; $touched = true; }
  if ($touched) $st['cards']++; }
echo json_encode($st), "\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$ids = array_values(array_unique(array_column($ops, 1))); if (!$ids) exit("nothing to do\n");
$bk = []; $r = $db->query("select * from oc_product_attribute where product_id in (" . implode(',', $ids) . ")"); while ($x = $r->fetch_assoc()) $bk[] = $x;
$b = rtrim($bdir, '/') . '/int_remap_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($bk, JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b\n";
$db->begin_transaction();
$del = $db->prepare("delete from oc_product_attribute where product_id=? and attribute_id=? and language_id in (2,3)");
$set = $db->prepare("insert into oc_product_attribute (product_id, attribute_id, language_id, text) values (?, ?, ?, ?) on duplicate key update text=values(text)");
foreach ($ops as $o) { if ($o[0] === 'del') { $del->bind_param('ii', $o[1], $o[2]); $del->execute(); }
  else { $set->bind_param('iiis', $o[1], $o[2], $o[3], $o[4]); if (!$set->execute()) { $db->rollback(); exit("failed\n"); } } }
$db->commit(); echo "written: " . count($ops) . " operations on " . count($ids) . " cards\n";
