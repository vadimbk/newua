<?php
// empties.php <config> - INT products: attribute rows where one language is empty and the other is not (what the page shows as a blank value)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
foreach (["ru empty" => "a2.text='' and a3.text<>''", "uk empty" => "a3.text='' and a2.text<>''"] as $k => $w) {
  $x = $db->query("select count(*) c, count(distinct p.product_id) p, sum(p.status=1 and p.quantity>0) instock, min(p.date_added) mi, max(p.date_added) ma from oc_product p join oc_product_attribute a2 on a2.product_id=p.product_id and a2.language_id=2 join oc_product_attribute a3 on a3.product_id=p.product_id and a3.language_id=3 and a3.attribute_id=a2.attribute_id where p.upc like 'INT-%' and $w")->fetch_assoc();
  echo "$k: ", json_encode($x), "\n";
  $x = $db->query("select count(*) c, count(distinct p.product_id) p from oc_product p join oc_product_attribute a2 on a2.product_id=p.product_id and a2.language_id=2 join oc_product_attribute a3 on a3.product_id=p.product_id and a3.language_id=3 and a3.attribute_id=a2.attribute_id where p.upc not like 'INT-%' and $w")->fetch_assoc();
  echo "   non-INT: ", json_encode($x), "\n"; }
