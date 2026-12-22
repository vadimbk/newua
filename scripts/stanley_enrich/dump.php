<?php
/** dump.php <config.php> : read only, all STANLEY cards (manufacturer 300) as JSON on stdout: names, texts (decoded), photos, attributes, categories. lsphp74. */
require $argv[1];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4'); $o = array(); $h = function ($s) { return html_entity_decode($s, ENT_QUOTES | ENT_HTML5, 'UTF-8'); };
$rows = function ($q) use ($m) { $r = $m->query($q); if (!$r) { fwrite(STDERR, $m->error); exit(1); } return $r->fetch_all(MYSQLI_ASSOC); };
$in = "(SELECT product_id FROM oc_product WHERE manufacturer_id=300)";
foreach ($rows("SELECT product_id, upc, mpn, isbn, ean, quantity, status, image FROM oc_product WHERE manufacturer_id=300 ORDER BY product_id") as $r) $o[$r['product_id']] = $r + array('name' => array(), 'desc' => array(), 'images' => array(), 'cats' => array());
foreach ($rows("SELECT product_id p, language_id l, name, description d FROM oc_product_description WHERE product_id IN $in") as $r) { $o[$r['p']]['name'][$r['l']] = $h($r['name']); $o[$r['p']]['desc'][$r['l']] = $h($r['d']); }
foreach ($rows("SELECT product_id p, image FROM oc_product_image WHERE product_id IN $in ORDER BY sort_order, product_image_id") as $r) $o[$r['p']]['images'][] = $r['image'];
foreach ($rows("SELECT c.product_id p, d.name FROM oc_product_to_category c JOIN oc_category_description d ON d.category_id=c.category_id AND d.language_id=2 WHERE c.product_id IN $in") as $r) $o[$r['p']]['cats'][] = $h($r['name']);
echo json_encode($o, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
