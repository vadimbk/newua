<?php
// orphan_rows.php <config.php> <backup_dir> [--apply]
// Card attribute rows whose attribute no longer exists (2026-12-19: 1969 "Минимальный заказ ..." on 5245 cards,
// 669, 1696): never shown, removed after a JSON backup (owner: "да, удали на обоих").
require '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_common.php';
$apply = in_array('--apply', $argv, true);
$m = db_connect($argv[1], false);
$w = "NOT EXISTS (SELECT 1 FROM oc_attribute a WHERE a.attribute_id=pa.attribute_id)";
$rows = rows($m, "SELECT pa.* FROM oc_product_attribute pa WHERE $w");
$by = array(); foreach ($rows as $r) $by[$r['attribute_id']] = ($by[$r['attribute_id']] ?? 0) + 1;
echo 'orphan rows: ', count($rows), ' ', json_encode($by), "\n";
if (!$apply || !$rows) { echo $apply ? "nothing to do\n" : "dry-run\n"; exit(0); }
$b = rtrim($argv[2], '/') . '/orphan_rows_' . $m->db_name . '_' . date('Ymd_His') . '.json';
file_put_contents($b, json_encode($rows, JSON_UNESCAPED_UNICODE)) or fail("cannot write $b");
q($m, "DELETE pa FROM oc_product_attribute pa WHERE $w");
echo "backup: $b\ndeleted: ", $m->affected_rows, "\n";
