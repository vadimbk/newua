<?php
/**
 * Product -> category move by Vadym's word (2026-12-22 "да, перенеси"): 7806786 ERD-10 (EMF detector) from 399 "Дозиметры"
 * to 87 "Специальные измерения", where the other ERD-10 card 7805936 is. Only oc_product_to_category changes; categories
 * themselves are not touched. lsphp74.
 *   move_cat.php <config.php> <journal dir> [apply]      rollback: move_cat.php <config.php> --rollback=<journal>
 */
$MOVE = array(array(7806786, 399, 87));
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$links = function ($p) use ($m) { return array_map('intval', array_column($m->query("SELECT category_id FROM oc_product_to_category WHERE product_id=$p ORDER BY 1")->fetch_all(MYSQLI_ASSOC), 'category_id')); };
if (strpos($argv[2], '--rollback=') === 0) {
    $J = json_decode(file_get_contents(substr($argv[2], 11)), true); if (!$J) exit("bad journal\n");
    $m->begin_transaction();
    foreach ($J as $p => $cats) { $m->query("DELETE FROM oc_product_to_category WHERE product_id=" . (int)$p); foreach ($cats as $c) $m->query("INSERT INTO oc_product_to_category SET product_id=" . (int)$p . ", category_id=" . (int)$c); }
    $m->commit(); exit("rolled back\n");
}
$go = isset($argv[3]) && $argv[3] === 'apply'; $J = array();
foreach ($MOVE as $x) {
    list($p, $from, $to) = $x; $J[$p] = $links($p);
    echo "$p: ", implode(',', $J[$p]), " -> $from to $to\n";
    if (!in_array($from, $J[$p])) exit("$p is not in $from, stop\n");
}
if (!$go) exit("dry run\n");
$jf = "$argv[2]/move_cat_" . DB_DATABASE . '_' . date('Ymd_His') . '.json';
if (!file_put_contents($jf, json_encode($J))) exit("journal not written\n");
$m->begin_transaction();
foreach ($MOVE as $x) {
    list($p, $from, $to) = $x;
    $m->query("DELETE FROM oc_product_to_category WHERE product_id=$p AND category_id=$from");
    $m->query("INSERT IGNORE INTO oc_product_to_category SET product_id=$p, category_id=$to");
    $now = $links($p); if (in_array($from, $now) || !in_array($to, $now)) { $m->rollback(); exit("$p: read back differs, rolled back\n"); }
    echo "$p now in ", implode(',', $now), "\n";
}
$m->commit(); echo "journal $jf\n";
