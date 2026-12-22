<?php
/** ean_field_clear.php --config=<config.php> --out=<dir> [--apply]: BOSCH cards (manufacturer 291) whose `ean` (= UKTZED code, read by SalesDrive
 *  as "uktzed") holds an EAN barcode (12-14 digits): the barcode goes to isbn when isbn is empty (valid check digit only), `ean` becomes empty.
 *  Real UKTZED codes (10 digits) are kept. Journal ean_clear_<db>_<time>.json in --out. lsphp74 */
$o = getopt('', array('config:', 'out:', 'apply')); require $o['config'];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8');
function ean_ok($e) { if (!preg_match('/^\d{13}$/', $e)) return false; $s = 0; for ($i = 0; $i < 12; $i++) $s += $e[$i] * ($i % 2 ? 3 : 1); return (10 - $s % 10) % 10 == (int)$e[12]; }
$J = array(); $n = array('cleared' => 0, 'to isbn' => 0, 'isbn kept' => 0);
$m->query('START TRANSACTION');
foreach ($m->query("SELECT product_id, ean, isbn FROM oc_product WHERE manufacturer_id=291 AND REPLACE(ean,' ','') REGEXP '^[0-9]{12,14}$'") as $r) {
    $pid = (int)$r['product_id']; $e = str_replace(' ', '', $r['ean']); $J[$pid] = array('ean' => $r['ean'], 'isbn' => $r['isbn']); $set = "ean=''";
    if ($r['isbn'] === '' && ean_ok($e)) { $set .= ", isbn='" . $m->real_escape_string($e) . "'"; $n['to isbn']++; } else $n['isbn kept']++;
    $n['cleared']++; if (isset($o['apply'])) $m->query("UPDATE oc_product SET $set WHERE product_id=$pid");
}
if (isset($o['apply'])) { $f = $o['out'] . '/ean_clear_' . DB_DATABASE . '_' . date('Ymd_His') . '.json'; if (!file_put_contents($f, json_encode($J))) { $m->query('ROLLBACK'); exit(1); } $m->query('COMMIT'); echo json_encode($n), " journal $f\n"; }
else { $m->query('ROLLBACK'); echo json_encode($n), " dry run\n"; }
