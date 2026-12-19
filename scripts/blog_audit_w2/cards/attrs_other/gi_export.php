<?php
// gi_export.php <config> <out_values.tsv> <out_names.tsv> - GI cards: distinct Cyrillic RU attribute values whose UK row is missing or
// empty (with the attribute names they occur under, for context), and attributes used by GI whose UK name equals the RU name.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]); $d = fn($s) => html_entity_decode($s, ENT_QUOTES, 'UTF-8');
$r = $db->query("select r.text, group_concat(distinct d2.name separator ' | ') ctx, count(*) n from oc_product p join oc_product_attribute r on r.product_id=p.product_id and r.language_id=2 and r.text<>'' join oc_attribute_description d2 on d2.attribute_id=r.attribute_id and d2.language_id=2 left join oc_product_attribute u on u.product_id=r.product_id and u.attribute_id=r.attribute_id and u.language_id=3 where p.upc like 'GI-%' and (u.product_id is null or u.text='') and r.text regexp '[а-яА-ЯёЁ]' group by r.text order by n desc");
$f = fopen($argv[2], 'w'); fwrite($f, "ru\tattribute_names\tcount\tuk\n"); $n = 0;
while ($x = $r->fetch_assoc()) { $n++; fwrite($f, str_replace(["\t", "\n", "\r"], ' ', $d($x['text'])) . "\t" . mb_substr($d($x['ctx']), 0, 120) . "\t{$x['n']}\t\n"); }
echo "values: $n\n";
$r = $db->query("select distinct d2.attribute_id, d2.name from oc_product p join oc_product_attribute r on r.product_id=p.product_id and r.language_id=2 join oc_attribute_description d2 on d2.attribute_id=r.attribute_id and d2.language_id=2 join oc_attribute_description d3 on d3.attribute_id=r.attribute_id and d3.language_id=3 where p.upc like 'GI-%' and (d3.name=d2.name or d3.name='') and d2.name regexp '[а-яА-ЯёЁ]'");
$f = fopen($argv[3], 'w'); fwrite($f, "attribute_id\tru\tuk\n"); $n = 0;
while ($x = $r->fetch_assoc()) { $n++; fwrite($f, "{$x['attribute_id']}\t" . $d($x['name']) . "\t\n"); }
echo "names: $n\n";
