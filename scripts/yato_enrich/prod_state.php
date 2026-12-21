<?php
/** prod_state.php <config.php> <ids.json> <out.json>: full card state (text fields, photos, attributes by name pair) for the staging -> production comparison. Read only. lsphp74 */
ini_set('memory_limit', '3G'); require $argv[1]; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4'); $o = array('db' => DB_DATABASE, 'cards' => array(), 'names' => array(), 'used' => array());
foreach (array_chunk(json_decode(file_get_contents($argv[2]), true), 1000) as $c) { $in = implode(',', array_map('intval', $c));
	foreach ($m->query("SELECT product_id p, sku, upc, status, quantity, image FROM oc_product WHERE product_id IN ($in)") as $r) $o['cards'][$r['p']] = array('sku' => $r['sku'], 'upc' => $r['upc'], 'status' => $r['status'], 'quantity' => $r['quantity'], 'image' => $r['image'], 'text' => array(), 'attrs' => array(), 'images' => array());
	foreach ($m->query("SELECT product_id p, language_id l, name, description, tag, meta_title, meta_description, meta_keyword, custom_alt, custom_h1, custom_h2, custom_imgtitle, custom_title FROM oc_product_description WHERE language_id IN (2,3) AND product_id IN ($in)") as $r) { $p = $r['p']; $l = $r['l']; unset($r['p'], $r['l']); $o['cards'][$p]['text'][$l] = $r; }
	foreach ($m->query("SELECT product_id p, attribute_id a, language_id l, text t FROM oc_product_attribute WHERE product_id IN ($in) ORDER BY product_id, attribute_id, language_id") as $r) $o['cards'][$r['p']]['attrs'][$r['a']][$r['l']] = $r['t'];
	foreach ($m->query("SELECT product_image_id id, product_id p, image i, sort_order s FROM oc_product_image WHERE product_id IN ($in) ORDER BY product_id, sort_order, product_image_id") as $r) $o['cards'][$r['p']]['images'][] = array((int)$r['id'], $r['i'], (int)$r['s']);
}
foreach ($m->query("SELECT attribute_id a, language_id l, name n FROM oc_attribute_description WHERE language_id IN (2,3)") as $r) $o['names'][$r['a']][$r['l']] = $r['n'];
foreach ($m->query("SELECT attribute_id a, attribute_group_id g FROM oc_attribute") as $r) $o['group'][$r['a']] = (int)$r['g'];
foreach ($m->query("SELECT attribute_id a, COUNT(*) c FROM oc_product_attribute GROUP BY attribute_id") as $r) $o['used'][$r['a']] = (int)$r['c'];
file_put_contents($argv[3], json_encode($o, JSON_UNESCAPED_UNICODE)); echo DB_DATABASE, ' ', count($o['cards']), " cards\n";
