<?php // bl.php <ls|prod> NNN: product block + related of an article. ONE site per process: the DB_* constants of the first config stay, so a loop over both sites reads the first base twice (old aNNN/bl.php did that)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$id=(int)$argv[2];
$db=blog_db($argv[1]=='prod'?'/var/www/radio-shop.com.ua/html/config.php':'/var/www/ls.radio-shop.com.ua/html/config.php'); $db->query("SET SESSION TRANSACTION READ ONLY");
$b=$db->query("select group_concat(product_id) from oc_oct_blogarticle_product_block where blogarticle_id=$id")->fetch_row()[0]; $r=$db->query("select group_concat(product_id) from oc_oct_blogarticle_related_product where blogarticle_id=$id")->fetch_row()[0];
echo "$argv[1] base=".$db->query('select database()')->fetch_row()[0]." block=$b related=$r\n";
