<?php
/** cur_images.php --config=<config.php> --ids=<file> --out=<json>: read only. pid -> [main image, gallery images in sort order] (paths below image/). */
$o = array(); foreach (array_slice($argv, 1) as $a) if (preg_match('/^--([a-z-]+)=(.*)$/', $a, $m)) $o[$m[1]] = $m[2];
require $o['config'];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$ids = implode(',', array_filter(array_map('intval', file($o['ids'])))); $out = array();
$q = $m->query("SELECT product_id, image FROM oc_product WHERE product_id IN ($ids)");
while ($r = $q->fetch_row()) $out[$r[0]] = array($r[1]);
$q = $m->query("SELECT product_id, image FROM oc_product_image WHERE product_id IN ($ids) ORDER BY product_id, sort_order, product_image_id");
while ($r = $q->fetch_row()) $out[$r[0]][] = $r[1];
file_put_contents($o['out'], json_encode($out, JSON_UNESCAPED_UNICODE)); echo count($out), " cards\n";
