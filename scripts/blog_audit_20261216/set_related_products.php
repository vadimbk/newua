<?php
// Replace the related products of one blog article (oc_oct_blogarticle_related_product).
// Usage: lsphp74 set_related_products.php <config.php> <article_id> <pid,pid,...> <backup_dir> [--apply]
// Products are written as given. Each product must exist and be enabled.
// Before writing, the current rows are saved to <backup_dir>/blog_<id>_related_products_before_<timestamp>.json.
require __DIR__ . '/lib.php';
[$cfg, $id, $list, $bdir] = [$argv[1], (int)$argv[2], $argv[3], $argv[4]];
$apply = in_array('--apply', $argv, true);
$pids = array_map('intval', explode(',', $list));
if (!$id || !$pids || in_array(0, $pids, true) || count(array_unique($pids)) !== count($pids)) { fwrite(STDERR, "bad arguments\n"); exit(1); }
$db = blog_db($cfg);
if (!$db->query("select 1 from oc_oct_blogarticle where blogarticle_id=$id")->num_rows) { fwrite(STDERR, "no article $id\n"); exit(1); }
$cur = $db->query("select * from oc_oct_blogarticle_related_product where blogarticle_id=$id")->fetch_all(MYSQLI_ASSOC);
$show = function ($pid) use ($db) {
  $p = $db->query("select p.status, p.quantity, d.name from oc_product p join oc_product_description d on d.product_id=p.product_id and d.language_id=2 where p.product_id=$pid")->fetch_assoc();
  return $p ? sprintf("%d status=%d qty=%d %s", $pid, $p['status'], $p['quantity'], blog_render($p['name'])) : "$pid MISSING";
};
echo "current:\n"; foreach ($cur as $r) echo "  " . $show((int)$r['product_id']) . "\n";
echo "new:\n";
foreach ($pids as $pid) {
  $line = $show($pid); echo "  $line\n";
  if (strpos($line, 'MISSING') !== false || strpos($line, 'status=1') === false) { fwrite(STDERR, "product $pid missing or disabled\n"); exit(1); }
}
$a = array_map('intval', array_column($cur, 'product_id')); $b = $pids; sort($a); sort($b);
if ($a === $b) { echo "same\n"; exit(0); }   // related products have no order
if (!$apply) { echo "dry-run\n"; exit(0); }
$bfile = rtrim($bdir, '/') . "/blog_{$id}_related_products_before_" . date('Ymd_His') . '.json';
if (file_put_contents($bfile, json_encode($cur, JSON_PRETTY_PRINT)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bfile\n";
$db->begin_transaction();
try {
  $db->query("delete from oc_oct_blogarticle_related_product where blogarticle_id=$id");
  $ins = $db->prepare("insert into oc_oct_blogarticle_related_product (blogarticle_id, product_id) values (?, ?)");
  foreach ($pids as $i => $pid) { $ins->bind_param('ii', $id, $pid); $ins->execute(); if ($ins->affected_rows !== 1) throw new RuntimeException("insert failed for $pid"); }
  $db->commit();
} catch (Throwable $e) { $db->rollback(); fwrite(STDERR, "ROLLBACK: " . $e->getMessage() . "\n"); exit(1); }
echo "written\n";
