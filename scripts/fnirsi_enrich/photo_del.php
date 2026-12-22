<?php
/**
 * Gallery rows with a photo of another product, removed by hand decision (contact sheets). lsphp74.
 *   photo_del.php <config.php> <journal dir> [apply]
 * 7804203 "HS02A-K" (F245-K): catalog/masteram/soldering-tip-fnirsi-hs02a-k-1.jpg shows the HS02B-K (F210) tip.
 */
$DEL = array(array(7804203, 'catalog/masteram/soldering-tip-fnirsi-hs02a-k-1.jpg'));
require $argv[1]; $dir = $argv[2]; $go = isset($argv[3]) && $argv[3] === 'apply';
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$J = array();
foreach ($DEL as $d) { $st = $m->prepare('SELECT product_image_id, product_id, image, sort_order FROM oc_product_image WHERE product_id=? AND image=?'); $st->bind_param('is', $d[0], $d[1]); $st->execute(); foreach ($st->get_result()->fetch_all(MYSQLI_ASSOC) as $r) $J[] = $r; }
echo count($J), " rows: ", json_encode($J), "\n";
if (!$go) exit;
$db = $m->query('SELECT DATABASE()')->fetch_row()[0]; $jf = "$dir/photo_del_{$db}_" . date('Ymd_His') . '.json';
if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) exit("journal not written\n");
foreach ($J as $r) $m->query('DELETE FROM oc_product_image WHERE product_image_id=' . (int)$r['product_image_id']);
echo "deleted ", count($J), ", journal $jf\n";
