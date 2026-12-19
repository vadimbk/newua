<?php
// fix_shifted.php <config.php> <spec.json> <backup_dir> [--apply] - 2026-12-19: 14 Uni-T / Rigol cards (2017-2018) whose
// UK attribute texts were shifted by one row (SEO title/description/keywords and description HTML leaked in).
// spec.json rows: {p, a, ru|null, uk} sets UK (and RU when given); {p, a, del:1} deletes the attribute in both languages.
// Values are stored htmlspecialchars-encoded like the rest of the table (blog_store, round-trip checked).
// After --apply the products' hashes in storage/lscache_autopurge_state.json are invalidated (under the module's flock),
// so the next DMPRO call purges their pages (attributes are not part of the autopurge snapshot).
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $specf, $bdir] = [$argv[1], $argv[2], $argv[3]];
$apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$spec = json_decode(file_get_contents($specf), true) or exit("bad spec\n");
$ids = array_values(array_unique(array_map(fn($r) => (int)$r['p'], $spec)));
$in = implode(',', $ids);
$backup = []; $r = $db->query("select * from oc_product_attribute where product_id in ($in)");
while ($x = $r->fetch_assoc()) $backup[] = $x;
$cur = []; foreach ($backup as $x) $cur[$x['product_id']][$x['attribute_id']][$x['language_id']] = blog_render($x['text']);
$ops = [];
foreach ($spec as $s) { [$p, $a] = [(int)$s['p'], (int)$s['a']];
  if (!empty($s['del']) && !isset($cur[$p][$a])) continue;  // already deleted (re-run)
  if (!isset($cur[$p][$a][2]) || !isset($cur[$p][$a][3])) { fwrite(STDERR, "$p/$a: RU or UK row missing\n"); exit(1); }
  if (!empty($s['del'])) { $ops[] = ['del', $p, $a]; echo "$p/$a DEL  RU: {$cur[$p][$a][2]}\n"; continue; }
  foreach ([2 => $s['ru'], 3 => $s['uk']] as $l => $v) {
    if ($v === null || $v === $cur[$p][$a][$l]) continue;
    $ops[] = ['set', $p, $a, $l, $v];
    echo "$p/$a/$l: ", mb_substr(str_replace("\n", ' ', $cur[$p][$a][$l]), 0, 70), "\n      -> $v\n"; } }
echo count($ops), " operations on ", count($ids), " products\n";
if (!$apply) { echo "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/shifted_attrs_before_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) or exit(1);
echo "backup: $b\n";
$db->begin_transaction();
$u = $db->prepare("update oc_product_attribute set text=? where product_id=? and attribute_id=? and language_id=?");
$d = $db->prepare("delete from oc_product_attribute where product_id=? and attribute_id=?");
foreach ($ops as $o) {
  if ($o[0] === 'del') { $d->bind_param('ii', $o[1], $o[2]); $d->execute(); $ok = $d->affected_rows === 2; }
  else { $t = blog_store($o[4]); $u->bind_param('siii', $t, $o[1], $o[2], $o[3]); $u->execute(); $ok = $u->affected_rows === 1; }
  if (!$ok) { $db->rollback(); fwrite(STDERR, "failed: " . json_encode($o, JSON_UNESCAPED_UNICODE) . "\n"); exit(1); } }
$db->commit();
echo "written\n";
// cache: invalidate autopurge snapshot hashes (prod has the module; ls has no state file)
$root = dirname(dirname($cfg)); $st = "$root/storage/lscache_autopurge_state.json"; $lk = "$root/storage/lscache_autopurge.lock";
if (is_file($st)) { $h = fopen($lk, 'c'); flock($h, LOCK_EX);
  $j = json_decode(file_get_contents($st), true);
  if (is_array($j)) { foreach ($ids as $id) if (isset($j[$id])) $j[$id] = 'invalidated'; file_put_contents($st, json_encode($j)); echo "autopurge state: ", count($ids), " ids invalidated\n"; }
  flock($h, LOCK_UN); fclose($h); }
else echo "no autopurge state at $st\n";
