<?php
// Write data/attr_out.json ([{f: x|n, l, name, old, new}]): x = attribute value of one language (matched by attribute name + old value),
// n = attribute name. Values match byte for byte, JSON backup of the touched rows, one transaction.
// Usage: lsphp74 apply_attr.php <ls|prod> [--apply]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$site = $argv[1]; $apply = in_array('--apply', $argv, true);
if (!in_array($site, ['ls', 'prod'], true)) { fwrite(STDERR, "site?\n"); exit(1); }
$db = blog_db($site === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$J = json_decode(file_get_contents(__DIR__ . '/data/attr_out.json'), true); if (!$J) { fwrite(STDERR, "bad json\n"); exit(1); }
$bk = []; $up = [];
foreach (['x', 'n'] as $pass) foreach ($J as $r) { // values first: they are matched by the old attribute name
  if ($r['f'] !== $pass || $r['old'] === $r['new']) continue;
  $l = (int)$r['l']; $o = $db->real_escape_string($r['old']); $nm = $db->real_escape_string($r['name']);
  $q = $pass === 'x'
    ? "select a.* from oc_product_attribute a join oc_attribute_description d on d.attribute_id=a.attribute_id and d.language_id=a.language_id where a.language_id=$l and binary a.text=binary '$o' and binary d.name=binary '$nm'"
    : "select * from oc_attribute_description where language_id=$l and binary name=binary '$o'";
  $res = $db->query($q);
  while ($x = $res->fetch_assoc()) { $bk[$pass][] = $x; $up[] = [$pass, $x, $r['new']]; }
}
$ids = array_column($bk['x'] ?? [], 'product_id');
foreach ($bk['n'] ?? [] as $n) foreach ($db->query("select product_id from oc_product_attribute where attribute_id=" . (int)$n['attribute_id'])->fetch_all() as $z) $ids[] = $z[0];
if ($up) file_put_contents(__DIR__ . "/data/attr_ids_$site.txt", implode("\n", array_unique($ids)) . "\n");
echo "$site: rows to update " . count($up) . ' (values ' . count($bk['x'] ?? []) . ', names ' . count($bk['n'] ?? []) . ")\n";
if (!$apply || !$up) { echo "dry-run or nothing\n"; exit(0); }
$bf = '/var/www/radio-shop.com.ua/save/card_lang_fix_attr_' . $site . '_before_' . date('Ymd_His') . '.json';
if (!file_put_contents($bf, json_encode($bk, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT))) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bf\n"; $db->begin_transaction();
foreach ($up as [$pass, $x, $new]) {
  if ($pass === 'x') { $st = $db->prepare('update oc_product_attribute set text=? where product_id=? and attribute_id=? and language_id=?'); $st->bind_param('siii', $new, $x['product_id'], $x['attribute_id'], $x['language_id']); }
  else { $st = $db->prepare('update oc_attribute_description set name=? where attribute_id=? and language_id=?'); $st->bind_param('sii', $new, $x['attribute_id'], $x['language_id']); }
  $st->execute(); if ($st->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "affected {$st->affected_rows}, rolled back\n"); exit(1); }
}
$db->commit(); echo "written\n";
