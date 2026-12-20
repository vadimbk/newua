<?php
// Dump id, lang, status, quantity, upc, name, meta_title, meta_description, rendered description of the whole catalogue as JSON lines (read-only).
// Usage: lsphp74 dump_all.php <ls|prod>
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1] == 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$db->query("SET SESSION TRANSACTION READ ONLY");
$q = $db->query("select d.product_id i,d.language_id l,p.status s,p.quantity q,p.upc u,d.name n,d.meta_title t,d.meta_description m,d.description d from oc_product_description d join oc_product p using(product_id) where d.language_id in (2,3)", MYSQLI_USE_RESULT);
while ($r = $q->fetch_assoc()) { $r['d'] = blog_render($r['d']); echo json_encode($r, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE), "\n"; }
