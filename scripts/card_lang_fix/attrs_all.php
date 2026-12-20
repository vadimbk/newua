<?php
// Dump distinct attribute values per language with product counts (read-only). Usage: lsphp74 attrs_all.php <ls|prod>
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1] == 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$db->query("SET SESSION TRANSACTION READ ONLY");
$q = $db->query("select a.language_id l,d.name n,a.text x,b.text o,count(*) c,min(a.product_id) p from oc_product_attribute a join oc_attribute_description d on d.attribute_id=a.attribute_id and d.language_id=a.language_id left join oc_product_attribute b on b.product_id=a.product_id and b.attribute_id=a.attribute_id and b.language_id=5-a.language_id where a.language_id in (2,3) group by 1,2,3,4", MYSQLI_USE_RESULT);
while ($r = $q->fetch_assoc()) echo json_encode($r, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE), "\n";
