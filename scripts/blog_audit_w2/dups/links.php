<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db=blog_db($argv[1]);
foreach([337=>'luchshie-tokoizmeritelnye-kleshchi-kak-vybrat',323=>'kak-vybrat-luchshie-tokoizmeritelnye-kleshchi',344=>'kak-proverit-kondensator-multimetrom-ne-vypaivaya-ego-iz-platy',295=>'kak-vybrat-lazernyj-dalnomer',233=>'vidy-lazernyh-dalnomerov',127=>'osveshhenie-garazha-prodolzhenie'] as $id=>$s){
 $uk=$db->query("select keyword from oc_seo_url where query='blogarticle_id=$id' and language_id=3")->fetch_assoc()['keyword'];
 $c=[];
 foreach(['oc_oct_blogarticle_description'=>'blogarticle_id','oc_product_description'=>'product_id','oc_category_description'=>'category_id'] as $t=>$k){
  $r=$db->query("select distinct $k from $t where description like '%/$s\"%' or description like '%/$s&quot;%' or description like '%/uk/$uk\"%' or description like '%/uk/$uk&quot;%'");
  $ids=[]; while($x=$r->fetch_row()) $ids[]=$x[0]; $c[]="$t:".count($ids).($ids&&$t=='oc_oct_blogarticle_description'?'('.implode(',',$ids).')':'');}
 echo "$id /$s | uk /$uk | ".implode(' ',$c)."\n";}
