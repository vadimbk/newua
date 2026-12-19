<?php
// scan.php <config> - UK (lang 3) attribute texts that look like SEO meta / HTML leaked in (shifted columns)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$r = $db->query("select pa.product_id, pa.attribute_id, pa.text, p.status, p.quantity, p.date_added, p.upc, p.date_modified from oc_product_attribute pa join oc_product p using(product_id) where pa.language_id=3");
$by = [];
while ($x = $r->fetch_assoc()) { $t = html_entity_decode($x['text'], ENT_QUOTES, 'UTF-8');
  $sig = [];
  if (preg_match('/<\/?(li|p|ul|br|strong|span|div)/i', $t)) $sig[] = 'html';
  if (preg_match('/купити|за вигідною ціною|доставка по|✈|найкращою ціною/ui', $t)) $sig[] = 'seo';
  if (substr_count($t, ',') >= 6 && mb_strlen($t) > 60) $sig[] = 'kw';
  if (!$sig) continue;
  $id = $x['product_id']; $by[$id]['n'][] = $x['attribute_id'] . ':' . implode('+', $sig);
  $by[$id]['p'] = [$x['status'], $x['quantity'], substr($x['date_added'], 0, 10), $x['upc'], substr($x['date_modified'],0,10)]; }
$tot = 0;
foreach ($by as $id => $v) { $tot++;
  $nm = $db->query("select name from oc_product_description where product_id=$id and language_id=2")->fetch_assoc()['name'];
  $ru = $db->query("select count(*) c from oc_product_attribute where product_id=$id and language_id=2")->fetch_assoc()['c'];
  $uk = $db->query("select count(*) c from oc_product_attribute where product_id=$id and language_id=3")->fetch_assoc()['c'];
  echo "$id\tst={$v['p'][0]}\tq={$v['p'][1]}\t{$v['p'][2]}\tmod={$v['p'][4]}\t{$v['p'][3]}\tattrs ru/uk=$ru/$uk\t", implode(' ', $v['n']), "\t", mb_substr(html_entity_decode($nm), 0, 70), "\n"; }
echo "total $tot\n";
