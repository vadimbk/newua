<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]); $id = (int)$argv[2];
$p = $db->query("select product_id, model, sku, upc, quantity, status, date_added, date_modified, viewed from oc_product where product_id=$id")->fetch_assoc();
echo json_encode($p, JSON_UNESCAPED_UNICODE), "\n";
$r = $db->query("select pa.language_id l, pa.attribute_id a, ad.name, pa.text from oc_product_attribute pa left join oc_attribute_description ad on ad.attribute_id=pa.attribute_id and ad.language_id=pa.language_id where product_id=$id order by pa.attribute_id, pa.language_id");
while ($x = $r->fetch_assoc()) echo $x['l'], " | ", $x['a'], " | ", $x['name'], " | ", mb_substr(str_replace("\n", ' ', $x['text']), 0, 140), "\n";
