<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db($argv[1]); $r=$db->query("select query,language_id,keyword from oc_seo_url where query in ('product_id=7809683','product_id=7804414','product_id=7790769','product_id=7805179') order by query,language_id"); while($x=$r->fetch_assoc()) echo implode(' | ',$x),"\n";
