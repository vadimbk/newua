<?php
/** dump_brand.php <config.php> <manufacturer_id> <out.json>: raw texts, names, meta and attributes of one brand, with the attribute name pairs. Read only. lsphp74 */
require_once __DIR__ . '/../lib/attr_common.php'; $m = db_connect($argv[1], true); $b = (int)$argv[2]; $w = "product_id IN (SELECT product_id FROM oc_product WHERE manufacturer_id=$b)"; $S = array('cards' => array(), 'names' => array());
foreach (rows($m, "SELECT product_id p, language_id l, name, meta_title, description FROM oc_product_description WHERE $w AND language_id IN (2,3)") as $r) $S['cards'][$r['p']]['d'][$r['l']] = array($r['name'], $r['meta_title'], $r['description']);
foreach (rows($m, "SELECT product_id p, attribute_id a, language_id l, text FROM oc_product_attribute WHERE $w") as $r) $S['cards'][$r['p']]['a'][$r['a']][$r['l']] = $r['text'];
foreach (rows($m, "SELECT attribute_id a, language_id l, name FROM oc_attribute_description") as $r) $S['names'][$r['a']][$r['l']] = $r['name'];
foreach (rows($m, "SELECT attribute_id a, attribute_group_id g FROM oc_attribute") as $r) $S['group'][$r['a']] = $r['g'];
file_put_contents($argv[3], json_encode($S, JSON_UNESCAPED_UNICODE)); say(count($S['cards']) . ' cards');
