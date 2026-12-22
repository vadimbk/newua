<?php
/** ean_fix.php --config=<config.php> --tsv=<pid TAB old isbn TAB new isbn> [--apply]: isbn (EAN) set to the EAN of the Bosch page of the article;
 *  stops when a card's isbn is not the old value of the tsv; journal ean_fix_<db>_<time>.json next to the tsv. lsphp74 */
$o = getopt('', array('config:', 'tsv:', 'apply')); require $o['config'];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8');
$rows = array(); foreach (file($o['tsv']) as $l) { if ($l[0] === '#' || !trim($l)) continue; $rows[] = explode("\t", rtrim($l, "\n")); }
$m->query('START TRANSACTION'); $j = array();
foreach ($rows as $r) { list($pid, $old, $new) = $r; $pid = (int)$pid;
    $cur = $m->query("SELECT isbn FROM oc_product WHERE product_id=$pid")->fetch_row()[0];
    if ($cur !== $old) { $m->query('ROLLBACK'); fwrite(STDERR, "STOP $pid isbn '$cur' != '$old'\n"); exit(1); }
    $j[$pid] = $cur; if (isset($o['apply'])) $m->query("UPDATE oc_product SET isbn='" . $m->real_escape_string($new) . "' WHERE product_id=$pid"); }
if (isset($o['apply'])) { $f = dirname($o['tsv']) . '/ean_fix_' . DB_DATABASE . '_' . date('Ymd_His') . '.json'; file_put_contents($f, json_encode($j)); $m->query('COMMIT'); echo count($rows), " written, journal $f\n"; }
else { $m->query('ROLLBACK'); echo count($rows), " checked, dry run\n"; }
