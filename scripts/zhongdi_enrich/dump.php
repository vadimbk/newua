<?php
/** dump.php <config.php> <out.json>: Zhongdi cards (manufacturer 18 and the ids of pids_extra.txt) with texts, attributes and photos. Read only. lsphp74 */
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$o = array(); $w = "product_id IN (SELECT product_id FROM oc_product WHERE (manufacturer_id=18 OR product_id IN (".trim(file_get_contents(__DIR__."/pids_extra.txt")).")))";
foreach ($m->query("SELECT product_id, sku, upc, mpn, status, quantity, image FROM oc_product WHERE (manufacturer_id=18 OR product_id IN (".trim(file_get_contents(__DIR__."/pids_extra.txt")).")) ORDER BY product_id") as $r) $o[$r['product_id']] = $r + array('name' => array(), 'desc' => array(), 'attrs' => array(), 'images' => array());
foreach ($m->query("SELECT product_id, language_id, name, description FROM oc_product_description WHERE $w") as $r) { $o[$r['product_id']]['name'][$r['language_id']] = $r['name']; $o[$r['product_id']]['desc'][$r['language_id']] = $r['description']; }
foreach ($m->query("SELECT a.product_id, a.attribute_id, a.language_id, a.text, d.name FROM oc_product_attribute a JOIN oc_attribute_description d ON d.attribute_id=a.attribute_id AND d.language_id=a.language_id WHERE a.$w ORDER BY a.product_id, a.attribute_id, a.language_id") as $r) $o[$r['product_id']]['attrs'][] = array($r['attribute_id'], $r['language_id'], $r['name'], $r['text']);
foreach ($m->query("SELECT product_id, image, sort_order FROM oc_product_image WHERE $w ORDER BY product_id, sort_order, product_image_id") as $r) $o[$r['product_id']]['images'][] = $r['image'];
file_put_contents($argv[2], json_encode($o, JSON_UNESCAPED_UNICODE)); echo count($o), " cards\n";
