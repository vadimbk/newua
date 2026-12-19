<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db($argv[1]); $r=$db->query("select image from oc_product_image where product_id=7790769"); while($x=$r->fetch_row()) echo $x[0],"\n";
