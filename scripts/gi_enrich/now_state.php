<?php
/** now_state.php <config.php> <out json>: current RU name, text and attribute rows of every GI card (lost_text.py reads it). Read only. lsphp74 */
require_once __DIR__ . '/../lib/attr_common.php';
$m = db_connect($argv[1], true); $out = array();
foreach (rows($m, "SELECT p.product_id, d.name, d.description FROM oc_product p JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=2 WHERE p.upc LIKE 'GI-%'") as $r)
    $out[$r['product_id']] = array('name' => $r['name'], 'desc' => html_entity_decode($r['description'], ENT_QUOTES, 'UTF-8'), 'attrs' => array());
foreach (rows($m, "SELECT pa.product_id, ad.name, pa.text FROM oc_product_attribute pa JOIN oc_attribute_description ad ON ad.attribute_id=pa.attribute_id AND ad.language_id=2 JOIN oc_product p ON p.product_id=pa.product_id WHERE pa.language_id=2 AND p.upc LIKE 'GI-%'") as $r)
    if (isset($out[$r['product_id']])) $out[$r['product_id']]['attrs'][] = array($r['name'], $r['text']);
file_put_contents($argv[2], json_encode($out, JSON_UNESCAPED_UNICODE));
echo count($out), "\n";
