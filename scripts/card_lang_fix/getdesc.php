<?php // usage: getdesc.php <ls|prod> id/lang... ; current descriptions as JSON (read-only, one site per process)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1] == 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php'); $db->query("SET SESSION TRANSACTION READ ONLY");
$o = []; foreach (array_slice($argv, 2) as $k) { [$p, $l] = array_map('intval', explode('/', $k)); $o[$k] = blog_render($db->query("select description from oc_product_description where product_id=$p and language_id=$l")->fetch_row()[0]); }
echo json_encode($o, JSON_UNESCAPED_UNICODE);
