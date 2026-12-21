<?php // all_attrs.php <config.php>: attribute id, RU name, UK name, cards - read only
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$u = array(); foreach ($m->query("SELECT attribute_id, COUNT(DISTINCT product_id) c FROM oc_product_attribute GROUP BY attribute_id") as $r) $u[$r['attribute_id']] = $r['c'];
foreach ($m->query("SELECT r.attribute_id i, r.name a, k.name b FROM oc_attribute_description r JOIN oc_attribute_description k ON k.attribute_id=r.attribute_id AND k.language_id=3 WHERE r.language_id=2") as $r)
    echo $r['i'], "\t", preg_replace('/\s+/u', ' ', html_entity_decode($r['a'], ENT_QUOTES, 'UTF-8')), "\t", preg_replace('/\s+/u', ' ', html_entity_decode($r['b'], ENT_QUOTES, 'UTF-8')), "\t", isset($u[$r['i']]) ? $u[$r['i']] : 0, "\n";
