<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$r = $db->query("select attribute_id, language_id, name from oc_attribute_description where attribute_id in (12,13,15,17,20,23,36,43,82,152,158,271,1969) order by attribute_id, language_id");
while ($x = $r->fetch_assoc()) echo $x['attribute_id'], ' ', $x['language_id'], ' ', $x['name'], "\n";
echo "RU 1969 'Минимальный заказ' rows: ", $db->query("select count(*) c from oc_product_attribute where attribute_id=1969 and language_id=2")->fetch_assoc()['c'], "\n";
$r = $db->query("select language_id, text, count(*) c from oc_product_attribute where attribute_id=1969 group by language_id, text order by c desc limit 6");
while ($x = $r->fetch_assoc()) echo "  1969/", $x['language_id'], " x", $x['c'], ": ", mb_substr($x['text'], 0, 80), "\n";
