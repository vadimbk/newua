<?php
// Snapshot rendered blog texts: id/lang <TAB> visible text (tags stripped, whitespace collapsed) <TAB> md5 of html.
require __DIR__ . '/lib.php';
$db = blog_db($argv[1]);
$r = $db->query("select blogarticle_id, language_id, description from oc_oct_blogarticle_description order by 1,2");
while ($x = $r->fetch_row()) {
  $h = blog_render($x[2]);
  $t = trim(preg_replace('~\s+~u', ' ', str_replace("\u{00A0}", ' ', html_entity_decode(strip_tags($h), ENT_QUOTES, 'UTF-8'))));
  echo "$x[0]/$x[1]\t", str_replace("\t", ' ', $t), "\t", md5($h), "\n";
}
