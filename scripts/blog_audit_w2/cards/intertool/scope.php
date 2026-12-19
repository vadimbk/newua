<?php
// scope.php <config> - INT cards with (A) attributes whose RU name is Ukrainian (і/ї/є/ґ or apostrophe) or whose UK name is missing,
// (B) attribute rows with RU text empty and UK filled. Prints counts and in-stock split.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$ua = []; $r = $db->query("select a.attribute_id, d2.name n2, d3.name n3 from oc_attribute a left join oc_attribute_description d2 on d2.attribute_id=a.attribute_id and d2.language_id=2 left join oc_attribute_description d3 on d3.attribute_id=a.attribute_id and d3.language_id=3");
while ($x = $r->fetch_assoc()) { $n2 = html_entity_decode($x['n2'] ?? '', ENT_QUOTES, 'UTF-8');
  if (preg_match("/[іїєґІЇЄҐ']/u", $n2) || trim($x['n3'] ?? '') === '') $ua[(int)$x['attribute_id']] = 1; }
echo "attributes with Ukrainian RU name or no UK name: ", count($ua), "\n";
$in = implode(',', array_keys($ua));
foreach (["INT" => "p.upc like 'INT-%'", "other" => "p.upc not like 'INT-%'"] as $k => $w) {
  $x = $db->query("select count(distinct p.product_id) p, count(distinct if(p.status=1 and p.quantity>0, p.product_id, null)) instock, count(distinct if(p.status=1, p.product_id, null)) enabled from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id where pa.attribute_id in ($in) and $w")->fetch_assoc();
  echo "$k cards with such attributes: ", json_encode($x), "\n"; }
$x = $db->query("select count(distinct p.product_id) p from oc_product p where p.upc like 'INT-%'")->fetch_assoc(); echo "INT cards total: {$x['p']}\n";
$r = $db->query("select year(p.date_added) y, count(distinct p.product_id) c from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id where pa.attribute_id in ($in) and p.upc like 'INT-%' group by y");
while ($x = $r->fetch_assoc()) echo "  {$x['y']}: {$x['c']}\n";
