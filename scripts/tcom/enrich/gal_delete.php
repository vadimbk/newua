<?php
/**
 * gal_delete.php: remove gallery rows (oc_product_image) of given cards, with a journal; files on disk are kept.
 *   lsphp74 gal_delete.php --config=html/config.php --list=<json [[pid, image path below image/]]> --save=<dir> [--apply]
 *   lsphp74 gal_delete.php --config=html/config.php --rollback=<journal json>
 * Without --apply it only prints the rows that would go. A pair that is not in the DB stops the run.
 */
$o = array();
foreach (array_slice($argv, 1) as $a) if (preg_match('/^--([a-z]+)(?:=(.*))?$/', $a, $mm)) $o[$mm[1]] = isset($mm[2]) ? $mm[2] : true;
if (empty($o['config'])) exit("--config needed\n");
require $o['config'];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $m->set_charset('utf8mb4');
echo 'DB ' . DB_DATABASE . "\n";
if (!empty($o['rollback'])) {
    $J = json_decode(file_get_contents($o['rollback']), true); $m->begin_transaction();
    foreach ($J as $r) {
        $m->query(sprintf("INSERT INTO oc_product_image SET product_image_id=%d, product_id=%d, image='%s', sort_order=%d",
            $r['product_image_id'], $r['product_id'], $m->real_escape_string($r['image']), $r['sort_order'])) or exit($m->error . "\n");
    }
    $m->commit(); echo 'restored ' . count($J) . "\n"; exit;
}
if (empty($o['list']) || empty($o['save'])) exit("--list and --save needed\n");
$L = json_decode(file_get_contents($o['list']), true); $rows = array();
foreach ($L as $x) {
    list($pid, $img) = $x;
    $r = $m->query(sprintf("SELECT product_image_id, product_id, image, sort_order FROM oc_product_image WHERE product_id=%d AND image='%s'", $pid, $m->real_escape_string($img)));
    $f = $r->fetch_all(MYSQLI_ASSOC);
    if (count($f) !== 1) exit("$pid $img: " . count($f) . " rows\n");
    $rows[] = $f[0]; echo "$pid\t$img\n";
}
if (empty($o['apply'])) { echo count($rows) . " rows (dry run)\n"; exit; }
@mkdir($o['save'], 0775, true);
$jf = $o['save'] . '/gal_delete_journal_' . DB_DATABASE . '_' . date('Ymd_His') . '.json';
file_put_contents($jf, json_encode($rows, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE));
$m->begin_transaction();
foreach ($rows as $r) $m->query('DELETE FROM oc_product_image WHERE product_image_id=' . (int)$r['product_image_id']) or exit($m->error . "\n");
$m->commit(); echo 'deleted ' . count($rows) . ", journal $jf\n";
