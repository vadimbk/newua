<?php
/** dump.php <config.php> <out.json> [brand,brand]: cards of the enriched brands that hold a kit or a purpose attribute, texts and rows RU+UK. Read only. lsphp74 */
ini_set('memory_limit', '2G'); require $argv[1];
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$B = isset($argv[3]) ? "'" . implode("','", explode(',', $argv[3])) . "'" : "'Cynel','UNI-T','Proskit','Zhongdi','YATO','VOREL','STHOR','FLO','LUND','Fala','VIROK'"; $N = "'Комплектация','В комплекте','Назначение','Применение'";
$o = array();
foreach ($m->query("SELECT pa.product_id, mf.name brand, pr.status, pa.attribute_id, pa.language_id, ad.name, pa.text FROM oc_product_attribute pa JOIN oc_attribute_description ad ON ad.attribute_id=pa.attribute_id AND ad.language_id=2 JOIN oc_product pr ON pr.product_id=pa.product_id JOIN oc_manufacturer mf ON mf.manufacturer_id=pr.manufacturer_id WHERE mf.name IN ($B) AND ad.name IN ($N) ORDER BY pa.product_id, pa.attribute_id, pa.language_id") as $r) {
	$p = $r['product_id']; if (!isset($o[$p])) $o[$p] = array('brand' => $r['brand'], 'status' => $r['status'], 'name' => array(), 'desc' => array(), 'attrs' => array());
	$o[$p]['attrs'][] = array((int)$r['attribute_id'], (int)$r['language_id'], $r['name'], $r['text']);
}
foreach (array_chunk(array_keys($o), 1000) as $c) foreach ($m->query("SELECT product_id, language_id, name, description FROM oc_product_description WHERE language_id IN (2,3) AND product_id IN (" . implode(',', $c) . ")") as $r) { $o[$r['product_id']]['name'][$r['language_id']] = $r['name']; $o[$r['product_id']]['desc'][$r['language_id']] = $r['description']; }
file_put_contents($argv[2], json_encode($o, JSON_UNESCAPED_UNICODE)); echo count($o), " cards\n";
