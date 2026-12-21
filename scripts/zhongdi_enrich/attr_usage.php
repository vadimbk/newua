<?php
/** attr_usage.php <config.php> <cards json> <out.tsv>: attributes used in the categories of the Zhongdi cards: id, RU name, UK name, cards of the brand, cards of these categories, samples. Read only. lsphp74 */
require $argv[1]; $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8');
$ids = implode(',', array_map('intval', array_keys(json_decode(file_get_contents($argv[2]), true))));
$cats = array(); foreach ($m->query("SELECT category_id, COUNT(*) n FROM oc_product_to_category WHERE product_id IN ($ids) GROUP BY category_id HAVING n>=3") as $r) $cats[] = (int)$r['category_id'];
$c = implode(',', $cats); $f = fopen($argv[3], 'w');
foreach ($m->query("SELECT r.attribute_id id, r.name ru, u.name uk, SUM(pa.product_id IN ($ids)) own, COUNT(*) n, GROUP_CONCAT(DISTINCT LEFT(pa.text,40) ORDER BY pa.product_id SEPARATOR ' ## ') s
  FROM oc_product_attribute pa JOIN oc_attribute_description r ON r.attribute_id=pa.attribute_id AND r.language_id=2 JOIN oc_attribute_description u ON u.attribute_id=pa.attribute_id AND u.language_id=3
  WHERE pa.language_id=2 AND pa.product_id IN (SELECT product_id FROM oc_product_to_category WHERE category_id IN ($c)) GROUP BY r.attribute_id ORDER BY own DESC, n DESC") as $r)
  fwrite($f, implode("\t", array($r['id'], $r['ru'], $r['uk'], $r['own'], $r['n'], mb_substr($r['s'], 0, 160, 'UTF-8'))) . "\n");
$q = $m->query("SELECT c.category_id, d.name, COUNT(*) n FROM oc_product_to_category c JOIN oc_category_description d ON d.category_id=c.category_id AND d.language_id=2 WHERE c.product_id IN ($ids) GROUP BY c.category_id ORDER BY n DESC");
foreach ($q as $r) echo $r['category_id'], ' ', $r['name'], ' ', $r['n'], "\n";
