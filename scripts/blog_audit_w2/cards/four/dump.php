<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db($argv[1]);
$ids=[7809683,7804414,7790769];
$r=$db->query("select product_id from oc_product_description where language_id=2 and name like '%YT-81480%'"); while($x=$r->fetch_row()) $ids[]=(int)$x[0];
foreach($ids as $id){
 $p=$db->query("select product_id,sku,upc,quantity,status,round(price*45) uah,image,date(date_modified) dm from oc_product where product_id=$id")->fetch_assoc();
 echo "######## ",implode(' | ',$p),"\n";
 $r=$db->query("select language_id,name,meta_title,description from oc_product_description where product_id=$id order by language_id");
 while($x=$r->fetch_assoc()){ $d=preg_replace('/\s+/u',' ',strip_tags(str_replace(['<br','</p','</li'],["\n<br","\n</p","\n</li"],blog_render($x['description']))));
  echo "## {$x['language_id']} name: ",blog_render($x['name']),"\n   title: ",blog_render($x['meta_title']),"\n   desc(",mb_strlen($d),"): ",mb_substr(html_entity_decode($d),0,700),"\n";}
 $r=$db->query("select pa.language_id,ad.name,pa.text from oc_product_attribute pa join oc_attribute_description ad on ad.attribute_id=pa.attribute_id and ad.language_id=pa.language_id where pa.product_id=$id and pa.language_id=2");
 while($x=$r->fetch_assoc()) echo "   attr: {$x['name']}: {$x['text']}\n";
}
