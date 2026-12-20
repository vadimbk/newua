<?php // usage: scan_swap.php <ls|prod> ; products whose RU description is mostly Ukrainian or UK description mostly Russian
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db($argv[1]=='prod'?'/var/www/radio-shop.com.ua/html/config.php':'/var/www/ls.radio-shop.com.ua/html/config.php'); $db->query("SET SESSION TRANSACTION READ ONLY");
$q=$db->query("select d.product_id,d.language_id,d.name,d.description,p.status,p.quantity,p.upc from oc_product_description d join oc_product p using(product_id) where d.language_id in (2,3)",MYSQLI_USE_RESULT);
$c=[2=>0,3=>0];
while($r=$q->fetch_assoc()){ $t=strip_tags(html_entity_decode(html_entity_decode($r['description'],ENT_QUOTES,'UTF-8'),ENT_QUOTES,'UTF-8'));
 $ru=preg_match_all('/[ыэъё]/ui',$t); $uk=preg_match_all('/[іїєґ]/ui',$t); $bad=$r['language_id']==2?$uk:$ru; $good=$r['language_id']==2?$ru:$uk;
 if($bad>=5){ $c[$r['language_id']]++; echo "{$r['product_id']} L{$r['language_id']} bad=$bad good=$good st={$r['status']} q={$r['quantity']} {$r['upc']} ".mb_substr($r['name'],0,60)."\n"; } }
echo "TOTAL L2={$c[2]} L3={$c[3]}\n";
