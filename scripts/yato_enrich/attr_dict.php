<?php
/** attr_dict.php <config.php> <out.tsv>: attributes with their RU/UK names, group, number of cards in the shop and on YATO cards. Read only. lsphp74 */
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$u = array(); foreach ($m->query("SELECT attribute_id a, COUNT(*) c FROM oc_product_attribute WHERE language_id=2 GROUP BY attribute_id") as $r) $u[$r['a']] = $r['c'];
$y = array(); foreach ($m->query("SELECT pa.attribute_id a, COUNT(*) c FROM oc_product_attribute pa JOIN oc_product p ON p.product_id=pa.product_id AND p.manufacturer_id=17 WHERE pa.language_id=2 GROUP BY pa.attribute_id") as $r) $y[$r['a']] = $r['c'];
$o = array(); foreach ($m->query("SELECT a.attribute_id a, a.attribute_group_id g, r.name ru, k.name uk FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2 JOIN oc_attribute_description k ON k.attribute_id=a.attribute_id AND k.language_id=3") as $r)
    if (isset($u[$r['a']])) $o[] = array($r['a'], $r['g'], $u[$r['a']], isset($y[$r['a']]) ? $y[$r['a']] : 0, html_entity_decode($r['ru'], ENT_QUOTES), html_entity_decode($r['uk'], ENT_QUOTES));
usort($o, function ($a, $b) { return $b[3] * 100000 + $b[2] <=> $a[3] * 100000 + $a[2]; });
$f = fopen($argv[2], 'w'); foreach ($o as $r) fwrite($f, implode("\t", $r) . "\n"); echo count($o), " attributes in use\n";
