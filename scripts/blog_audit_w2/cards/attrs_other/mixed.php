<?php
// mixed.php <config> - attribute rows with text in the wrong language: RU rows with Ukrainian-only letters or a Ukrainian
// attribute name (ru_ukr), UK rows with Russian-only letters (uk_ru). One line per row: kind, card, upc, status/qty, attribute, texts.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]); $d = fn($s) => html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8');
$Q = ['ru_ukr' => "pa.language_id=2 and pa.text<>'' and (d.name regexp '[іїєґІЇЄҐ]' or pa.text regexp '[іїєґІЇЄҐ]')",
      'uk_ru' => "pa.language_id=3 and pa.text regexp '[ыэъёЫЭЪЁ]'"];
foreach ($Q as $k => $c) {
  $r = $db->query("select p.product_id, p.upc, p.status, p.quantity, pa.attribute_id, d.name, pa.text,
     (select text from oc_product_attribute o where o.product_id=pa.product_id and o.attribute_id=pa.attribute_id and o.language_id=5-pa.language_id) other
     from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id join oc_attribute a on a.attribute_id=pa.attribute_id
     left join oc_attribute_description d on d.attribute_id=pa.attribute_id and d.language_id=pa.language_id where p.status=1 and $c order by p.upc");
  while ($x = $r->fetch_assoc()) echo "$k\t{$x['product_id']}\t{$x['upc']}\tq={$x['quantity']}\t{$x['attribute_id']}\t", $d($x['name']), "\t", mb_substr($d($x['text']), 0, 70), "\t|other: ", mb_substr($d($x['other'] ?? '-'), 0, 70), "\n"; }
