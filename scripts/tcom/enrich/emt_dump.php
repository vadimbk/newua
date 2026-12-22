<?php
/**
 * emt_dump.php --config=<config.php> --out=<file.json>: every card whose upc holds EMT- (status 1), current state, read only:
 * pid -> {upc, name, desc: {2, 3} (as stored), attrs: [[attribute_id, RU name, UK name, RU text, UK text]]}.
 */
$o = array(); foreach (array_slice($argv, 1) as $a) if (preg_match('/^--([a-z-]+)=(.*)$/', $a, $m)) $o[$m[1]] = $m[2];
require $o['config'];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$P = array();
$q = $m->query("SELECT p.product_id, p.upc, d.name FROM oc_product p JOIN oc_product_description d ON d.product_id = p.product_id AND d.language_id = 2 WHERE p.upc LIKE '%EMT-%' AND p.status = 1");
while ($r = $q->fetch_assoc()) $P[(int)$r['product_id']] = array('upc' => $r['upc'], 'name' => $r['name'], 'desc' => array(), 'attrs' => array());
$ids = implode(',', array_keys($P));
$q = $m->query("SELECT product_id, language_id, description FROM oc_product_description WHERE product_id IN ($ids) AND language_id IN (2, 3)");
while ($r = $q->fetch_assoc()) $P[(int)$r['product_id']]['desc'][(int)$r['language_id']] = $r['description'];
$q = $m->query("SELECT a.product_id, a.attribute_id, r.name rn, u.name un, a.text rt, (SELECT text FROM oc_product_attribute x WHERE x.product_id = a.product_id AND x.attribute_id = a.attribute_id AND x.language_id = 3) ut
    FROM oc_product_attribute a JOIN oc_attribute_description r ON r.attribute_id = a.attribute_id AND r.language_id = 2 JOIN oc_attribute_description u ON u.attribute_id = a.attribute_id AND u.language_id = 3
    WHERE a.product_id IN ($ids) AND a.language_id = 2");
while ($r = $q->fetch_assoc()) $P[(int)$r['product_id']]['attrs'][] = array((int)$r['attribute_id'], $r['rn'], $r['un'], $r['rt'], (string)$r['ut']);
file_put_contents($o['out'], json_encode($P, JSON_UNESCAPED_UNICODE)); echo count($P), " cards\n";
