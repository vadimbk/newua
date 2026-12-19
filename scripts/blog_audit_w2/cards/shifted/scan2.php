<?php
// scan2.php <config> [--detail] - products whose UK (lang 3) attribute holds text from another field:
// SEO meta (seo), HTML absent in the RU twin (html), a meta-keywords list (kw: >=5 commas, words, few digits).
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]); $det = in_array('--detail', $argv, true);
$d = fn($s) => html_entity_decode(html_entity_decode($s, ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8');
$ru = []; $r = $db->query("select product_id, attribute_id, text from oc_product_attribute where language_id=2");
while ($x = $r->fetch_assoc()) $ru[$x['product_id']][$x['attribute_id']] = $d($x['text']);
$r = $db->query("select pa.product_id, pa.attribute_id, pa.text from oc_product_attribute pa where pa.language_id=3");
$by = [];
while ($x = $r->fetch_assoc()) { $t = $d($x['text']); $id = $x['product_id']; $rt = $ru[$id][$x['attribute_id']] ?? ''; $s = '';
  if (preg_match('/купити|вигідною ціною|доставка по|✈|найкращою ціною|в Києві/ui', $t)) $s = 'seo';
  elseif (preg_match('/<\/?(li|p|ul|br|strong|span|div)\b/i', $t) && !preg_match('/<\/?(li|p|ul|br|strong|span|div)\b/i', $rt)) $s = 'html';
  elseif (substr_count($t, ',') >= 5 && substr_count($rt, ',') < 2 && preg_match_all('/\d/u', $t) < 0.05 * mb_strlen($t)) $s = 'kw';
  $dg = fn($z) => preg_replace('/\D/', '', $z);
  if (!$s && in_array('--num', $GLOBALS['argv'], true) && $dg($t) !== $dg($rt) && $dg($t) !== '' && trim($rt) !== '' && strpos($dg($rt), $dg($t)) !== 0 && strpos($dg($t), $dg($rt)) !== 0 && $x['attribute_id'] != 1969) $s = 'num';
  if ($s) $by[$id][] = [$x['attribute_id'], $s, $t, $rt]; }
$n = 0; $tot = ['st1' => 0, 'q>0' => 0, 'attrs' => 0];
foreach ($by as $id => $v) { $n++;
  $p = $db->query("select status, quantity, date_added, upc from oc_product where product_id=$id")->fetch_assoc();
  $nm = $d($db->query("select name from oc_product_description where product_id=$id and language_id=2")->fetch_assoc()['name']);
  $tot['st1'] += $p['status'] == 1; $tot['q>0'] += ($p['status'] == 1 && $p['quantity'] > 0); $tot['attrs'] += count($v);
  echo "$id\tst={$p['status']}\tq={$p['quantity']}\t", substr($p['date_added'], 0, 10), "\t{$p['upc']}\t", count($v), "\t", implode(' ', array_map(fn($a) => "$a[0]:$a[1]", $v)), "\t", mb_substr($nm, 0, 60), "\n";
  if ($det) foreach ($v as $a) echo "    $a[0] UK: ", mb_substr($a[2], 0, 110), "\n    $a[0] RU: ", mb_substr($a[3], 0, 110), "\n"; }
echo "products $n, enabled {$tot['st1']}, enabled+in stock {$tot['q>0']}, bad attr rows {$tot['attrs']}\n";
