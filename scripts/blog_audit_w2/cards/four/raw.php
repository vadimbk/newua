<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db($argv[1]);
foreach([7809683,7804414,7790769,7805179] as $id){ $r=$db->query("select language_id,description from oc_product_description where product_id=$id order by language_id");
 while($x=$r->fetch_assoc()) echo "### $id/{$x['language_id']}\n",blog_render($x['description']),"\n";}
