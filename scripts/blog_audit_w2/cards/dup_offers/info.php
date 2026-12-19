<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db($argv[1]);
foreach([7793977,7788848,7790519,7788834,869561,879258] as $id){
 $r=$db->query("select language_id,name,meta_title from oc_product_description where product_id=$id order by language_id");
 while($x=$r->fetch_assoc()) echo "$id/{$x['language_id']} name: ",blog_render($x['name'])," | title: ",blog_render($x['meta_title']),"\n";
 $rel=[]; $r=$db->query("select related_id from oc_product_related where product_id=$id"); while($x=$r->fetch_row()) $rel[]=$x[0];
 echo "   related(".count($rel)."): ",implode(',',array_slice($rel,0,12)),"\n";}
