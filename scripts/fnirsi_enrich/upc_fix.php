<?php
/**
 * Wrong supplier code on a FNIRSI card (Vadym 2026-12-23 "да, исправь все три"): 7804204 HS02A-C2 held MAST919802, the code of
 * HS02A-K (7804203); on masteram.com.ua HS02A-C2 is 919804. The import matches cards by upc, so the C2 card got the K price and stock.
 *   upc_fix.php <config.php> <journal dir> [apply]
 */
$FIX = array(7804204 => array('MAST919802', 'MAST919804'));
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$go = isset($argv[3]) && $argv[3] === 'apply'; $J = array();
foreach ($FIX as $p => $f) {
    $cur = $m->query("SELECT upc FROM oc_product WHERE product_id=$p")->fetch_row()[0];
    if ($cur !== $f[0]) exit("$p: upc is $cur, not {$f[0]}, stop\n");
    $taken = $m->query("SELECT product_id FROM oc_product WHERE upc LIKE '%" . $m->real_escape_string($f[1]) . "%'")->num_rows;
    if ($taken) exit("{$f[1]} is used by another card, stop\n");
    $J[$p] = $cur; echo "$p: $cur -> {$f[1]}\n";
}
if (!$go) exit("dry run\n");
$jf = "$argv[2]/upc_fix_" . DB_DATABASE . '_' . date('Ymd_His') . '.json';
if (!file_put_contents($jf, json_encode($J))) exit("journal not written\n");
foreach ($FIX as $p => $f) { $st = $m->prepare('UPDATE oc_product SET upc=? WHERE product_id=?'); $st->bind_param('si', $f[1], $p); $st->execute();
    echo "$p now ", $m->query("SELECT upc FROM oc_product WHERE product_id=$p")->fetch_row()[0], "\n"; }
echo "journal $jf\n";
