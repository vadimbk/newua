<?php
// fix_names.php <config.php> <backup_dir> <map.tsv>[,<map2.tsv>..] [--apply]
// Attribute names, 2026-12-19: (1) set RU/UK names from TSV maps (attribute_id, ru, uk; an empty cell keeps the name);
// (2) every other attribute name loses a trailing comma / colon ("Тип," -> "Тип"). Names stored the admin way: oc().
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/import_common.php';
[$cfg, $bdir, $maps] = [$argv[1], $argv[2], explode(',', $argv[3])];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$dec = fn($s) => html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8');
$M = [];
foreach ($maps as $f) { $L = file($f, FILE_IGNORE_NEW_LINES); array_shift($L);
  foreach ($L as $l) { if (trim($l) === '') continue; $c = explode("\t", $l);
    $id = (int)$c[0]; $ru = trim($c[1] ?? ''); $uk = trim($c[count($c) - 1] ?? '');
    if ($id) $M[$id] = [2 => $ru, 3 => $uk]; } }
$cur = []; $r = $db->query("select attribute_id, language_id, name from oc_attribute_description where language_id in (2,3)");
while ($x = $r->fetch_assoc()) $cur[(int)$x['attribute_id']][(int)$x['language_id']] = $x['name'];
$ops = []; $st = ['mapped' => 0, 'trimmed' => 0, 'missing_attr' => 0];
foreach ($cur as $id => $v) foreach ([2, 3] as $l) {
  if (!isset($v[$l]) && !(isset($M[$id]) && $M[$id][$l] !== '')) continue;  // missing UK row: inserted only when the map has a name
  $old = $dec($v[$l] ?? ''); $new = $old;
  if (isset($M[$id]) && $M[$id][$l] !== '') { $new = $M[$id][$l]; }
  $new = rtrim($new, " ,:");
  if ($new === '' || $new === $old) continue;
  $ops[] = [$id, $l, $v[$l] ?? null, $new]; isset($M[$id]) && $M[$id][$l] !== '' ? $st['mapped']++ : $st['trimmed']++; }
foreach (array_keys($M) as $id) if (!isset($cur[$id])) { $st['missing_attr']++; echo "map: attribute $id not in DB\n"; }
foreach (array_slice($ops, 0, 40) as $o) echo "$o[0]/$o[1]: ", $dec($o[2]), " -> $o[3]\n";
echo json_encode($st), "\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/attr_names_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode(array_map(fn($o) => ['attribute_id' => $o[0], 'language_id' => $o[1], 'name' => $o[2]], $ops), JSON_UNESCAPED_UNICODE)) or exit(1);
echo "backup: $b\n";
$s = $db->prepare("insert into oc_attribute_description (attribute_id, language_id, name) values (?, ?, ?) on duplicate key update name=values(name)");
foreach ($ops as [$id, $l, , $n]) { $t = oc_fit($n, 64); $s->bind_param('iis', $id, $l, $t); if (!$s->execute()) exit("failed $id/$l\n"); }
echo "written: " . count($ops) . "\n";
