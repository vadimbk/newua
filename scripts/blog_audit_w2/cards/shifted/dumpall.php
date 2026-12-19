<?php
// dumpall.php <config> id.. - RU/UK attribute table per product (attribute 1969 skipped: orphan, not shown on the site)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$d = fn($s) => html_entity_decode(html_entity_decode($s, ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8');
foreach (array_slice($argv, 2) as $id) { $id = (int)$id;
  $nm = $d($db->query("select name from oc_product_description where product_id=$id and language_id=2")->fetch_assoc()['name']);
  echo "== $id $nm\n";
  $t = [];
  $r = $db->query("select pa.attribute_id a, pa.language_id l, pa.text, ad.name, a.sort_order so, a.attribute_group_id g from oc_product_attribute pa join oc_attribute a using(attribute_id) left join oc_attribute_description ad on ad.attribute_id=pa.attribute_id and ad.language_id=pa.language_id where pa.product_id=$id order by a.attribute_group_id, a.sort_order, pa.attribute_id");
  while ($x = $r->fetch_assoc()) { $t[$x['a']]['so'] = "g{$x['g']}/s{$x['so']}"; $t[$x['a']][$x['l']] = [$x['name'], $d($x['text'])]; }
  foreach ($t as $a => $v) echo "$a\t{$v['so']}\t", $v[2][0] ?? '-', "\tRU: ", $v[2][1] ?? '', "\n\t\t\tUK: ", $v[3][1] ?? '', "\n"; }
