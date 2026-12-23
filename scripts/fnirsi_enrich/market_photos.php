<?php
/**
 * Photos from other shops and marketplaces for FNIRSI cards without maker photos (Vadym 2026-12-22 "Поставь фото других магазинов
 * и маркетплейсов"). Table market_photos.tsv: pid, main|extra, image path, source name; files in save/fnirsi_20261222/img/market/.
 * "main" replaces the main photo (7793739: the old main is the same shot with a supplier watermark, so it is not kept);
 * "extra" rows go to the gallery after the present ones. Files are copied into <shop>/html/image. lsphp74.
 *   market_photos.php <shop root> <journal dir> [apply] [--table=<tsv in this dir>]   rollback: market_photos.php <shop root> --rollback=<journal>
 * market_photos2.tsv (2026-12-23 "ставь цвета c cn. и картинки"): fnirsi.cn photos of FAM-02 and FNB38 (other colour / revision than the
 * card's own photo) and the red-board GM328 photos from Yandex Images; the card's own main photo stays.
 */
$root = rtrim($argv[1], '/'); require "$root/html/config.php";
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$src = __DIR__ . '/../../save/fnirsi_20261222/img/market';
if (isset($argv[2]) && strpos($argv[2], '--rollback=') === 0) {
    $J = json_decode(file_get_contents(substr($argv[2], 11)), true); if (!$J) exit("bad journal\n");
    $m->begin_transaction();
    foreach ($J['main'] as $pid => $img) { $st = $m->prepare('UPDATE oc_product SET image=? WHERE product_id=?'); $st->bind_param('si', $img, $pid); $st->execute(); }
    if ($J['new_ids']) $m->query('DELETE FROM oc_product_image WHERE product_image_id IN (' . implode(',', array_map('intval', $J['new_ids'])) . ')');
    $m->commit(); exit("rolled back\n");
}
$dir = $argv[2]; $go = in_array('apply', $argv, true); $table = 'market_photos.tsv';
foreach ($argv as $a) if (strpos($a, '--table=') === 0) $table = basename(substr($a, 8));
$rows = array_map(function ($l) { return explode("\t", rtrim($l, "\n")); }, file(__DIR__ . '/' . $table));
foreach ($rows as $r) if (!is_file("$src/" . basename($r[2]))) exit("missing file {$r[2]}\n");
$J = array('db' => DB_DATABASE, 'main' => array(), 'new_ids' => array());
foreach ($rows as $r) { $p = (int)$r[0]; if (!isset($J['main'][$p])) $J['main'][$p] = $m->query("SELECT image FROM oc_product WHERE product_id=$p")->fetch_row()[0]; }
foreach ($rows as $r) {
    $dst = "$root/html/image/{$r[2]}"; echo "{$r[0]} {$r[1]} {$r[2]}", is_file($dst) ? ' (file there)' : '', "\n";
    if ($go && !is_file($dst) && !copy("$src/" . basename($r[2]), $dst)) exit("copy failed $dst\n");
}
if (!$go) exit(count($rows) . " photos (dry run)\n");
$jf = "$dir/" . basename($table, '.tsv') . '_' . DB_DATABASE . '_' . date('Ymd_His') . '.json';
if (!file_put_contents($jf, json_encode($J))) exit("journal not written\n");
$m->begin_transaction();
foreach ($rows as $r) {
    $p = (int)$r[0];
    if ($r[1] === 'main') { $st = $m->prepare('UPDATE oc_product SET image=? WHERE product_id=?'); $st->bind_param('si', $r[2], $p); $st->execute(); continue; }
    if ($m->query("SELECT 1 FROM oc_product_image WHERE product_id=$p AND image='" . $m->real_escape_string($r[2]) . "'")->num_rows) continue;
    $so = (int)$m->query("SELECT COALESCE(MAX(sort_order),0)+1 FROM oc_product_image WHERE product_id=$p")->fetch_row()[0];
    $st = $m->prepare('INSERT INTO oc_product_image SET product_id=?, image=?, sort_order=?'); $st->bind_param('isi', $p, $r[2], $so); $st->execute();
    $J['new_ids'][] = $m->insert_id;
}
if (!file_put_contents($jf, json_encode($J))) { $m->rollback(); exit("journal not written\n"); }
$m->commit();
echo count($J['new_ids']), " gallery rows, ", count(array_filter($rows, function ($r) { return $r[1] === 'main'; })), " main photos, journal $jf\n";
