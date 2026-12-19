<?php
// metrics.php <config> - what shoppers see on INT cards: RU rows with Ukrainian attribute names, empty values, UK rows without a name.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$Q = [
 'ru_page_ukr_name' => "pa.language_id=2 and pa.text<>'' and (d.name regexp '[іїєґ]' or d.name like '%&#039;%' or d.name like '%''%')",
 'ru_page_empty_value' => "pa.language_id=2 and pa.text=''",
 'uk_page_empty_value' => "pa.language_id=3 and pa.text=''",
 'uk_row_no_name' => "pa.language_id=3 and pa.text<>'' and (d.name is null or d.name='')",
];
foreach (['INT' => "p.upc like 'INT-%'", 'other' => "p.upc not like 'INT-%'"] as $k => $w)
 foreach ($Q as $n => $c) { $x = $db->query("select count(distinct p.product_id) p, count(distinct if(p.quantity>0, p.product_id, null)) q from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id left join oc_attribute_description d on d.attribute_id=pa.attribute_id and d.language_id=pa.language_id where p.status=1 and $w and $c")->fetch_assoc();
  printf("%-6s %-22s cards %5d, in stock %5d\n", $k, $n, $x['p'], $x['q']); }
