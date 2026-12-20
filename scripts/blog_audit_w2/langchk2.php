<?php
// Usage: langchk2.php <ls|prod> ID... ; same text in RU and UK (copied language), attribute count per language
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$cfg = $argv[1] === 'ls' ? '/var/www/ls.radio-shop.com.ua/html/config.php' : '/var/www/radio-shop.com.ua/html/config.php';
$db = blog_db($cfg); $db->query("SET SESSION TRANSACTION READ ONLY");
foreach (array_slice($argv, 2) as $id) {
  $id = intval($id); $o = [];
  $a = $db->query("select name, description from oc_product_description where product_id=$id and language_id=2")->fetch_assoc();
  $b = $db->query("select name, description from oc_product_description where product_id=$id and language_id=3")->fetch_assoc();
  foreach (['name', 'description'] as $f) if (trim($a[$f]) !== '' && $a[$f] === $b[$f]) $o[] = "$f same RU=UK";
  if (trim($b['description']) === '') $o[] = 'UK description empty';
  $c = []; foreach ([2, 3] as $l) $c[$l] = $db->query("select count(*) from oc_product_attribute where product_id=$id and language_id=$l")->fetch_row()[0];
  if ($c[2] != $c[3]) $o[] = "attr count RU {$c[2]} UK {$c[3]}";
  $s = $db->query("select count(*) from oc_product_attribute a join oc_product_attribute b on b.product_id=a.product_id and b.attribute_id=a.attribute_id and b.language_id=3 where a.product_id=$id and a.language_id=2 and a.text=b.text and a.text regexp '[[:alpha:]]{4}'")->fetch_row()[0];
  if ($s) $o[] = "attr same text RU=UK: $s";
  echo "$id attrs {$c[2]}/{$c[3]} " . ($o ? implode('; ', $o) : 'ok') . "\n";
}
