<?php
// Export all text fields of the listed products (both languages) as JSON; descriptions rendered by blog_render.
// Usage: lsphp74 export.php <ls|prod> <ids file> > data/<site>.json
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1] == 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$db->query("SET SESSION TRANSACTION READ ONLY");
$ids = implode(',', array_map('intval', preg_split('/\s+/', trim(file_get_contents($argv[2])))));
$o = [];
$q = $db->query("select d.*,p.status,p.quantity,p.upc from oc_product_description d join oc_product p using(product_id) where d.language_id in (2,3) and d.product_id in ($ids) order by 1,2");
while ($r = $q->fetch_assoc()) { $r['description'] = blog_render($r['description']); $o[$r['product_id'] . '/' . $r['language_id']] = $r; }
$a = [];
$q = $db->query("select pa.product_id,pa.language_id,pa.attribute_id,ad.name,pa.text from oc_product_attribute pa left join oc_attribute_description ad on ad.attribute_id=pa.attribute_id and ad.language_id=pa.language_id where pa.language_id in (2,3) and pa.product_id in ($ids) order by 1,3,2");
while ($r = $q->fetch_assoc()) $a[$r['product_id'] . '/' . $r['language_id']][$r['attribute_id']] = [$r['name'], $r['text']];
echo json_encode(['desc' => $o, 'attr' => $a], JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
