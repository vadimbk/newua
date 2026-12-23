<?php
// Switch on new Tcom cards that were created off (no photo) once they have a main photo: lsphp74 new_enable.php <config.php> <ids comma list> <journal.json> [--apply]
require $argv[1];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$ids = implode(',', array_map('intval', explode(',', $argv[2])));
$rows = $m->query("SELECT product_id, status, image FROM oc_product WHERE product_id IN ($ids)")->fetch_all(MYSQLI_ASSOC);
$on = array_values(array_filter($rows, function ($r) { return (int)$r['status'] === 0 && $r['image'] !== ''; }));
echo count($rows), ' cards, to switch on ', count($on), "\n";
if (!in_array('--apply', $argv, true)) exit("dry run\n");
$m->begin_transaction();
foreach ($on as $r) $m->query("UPDATE oc_product SET status=1 WHERE product_id=" . (int)$r['product_id'] . " AND status=0");
file_put_contents($argv[3], json_encode(array_map(function ($r) { return array('product_id' => (int)$r['product_id'], 'old_status' => 0); }, $on)));
$m->commit(); echo "done, journal $argv[3]\n";
