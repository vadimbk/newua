<?php
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg,$id,$out]=[$argv[1],(int)$argv[2],$argv[3]];
$db=blog_db($cfg);
$r=$db->query("select d.*, a.viewed, a.date_added from oc_oct_blogarticle_description d join oc_oct_blogarticle a using(blogarticle_id) where blogarticle_id=$id order by language_id");
while($x=$r->fetch_assoc()){ $l=$x['language_id'];
 file_put_contents("$out/cur_$l.html", blog_render($x['description']));
 foreach(['name','shot_description','meta_title','meta_description','meta_keyword','keyword'] as $k) if(isset($x[$k])) echo "$l $k: ".blog_render($x[$k])."\n";
 echo "$l viewed={$x['viewed']} added={$x['date_added']} len=".mb_strlen(blog_render($x['description']))."\n";}
$r=$db->query("select keyword, language_id from oc_seo_url where query='blogarticle_id=$id'"); while($x=$r->fetch_assoc()) echo "url {$x['language_id']}: {$x['keyword']}\n";
