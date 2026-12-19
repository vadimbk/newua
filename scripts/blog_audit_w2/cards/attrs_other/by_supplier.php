<?php
// by_supplier.php <config> - enabled non-INT cards: attribute defects visible on the pages, per upc prefix.
// ru_ukr: RU row with a Ukrainian attribute name or Ukrainian-only letters in the text; ru_empty / uk_empty: blank value shown;
// uk_noname: UK row whose attribute has no UK name (attribute 1969 excluded: it has no oc_attribute row, never shown);
// uk_ru: UK text with Russian-only letters (ы э ъ ё) = untranslated.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1]);
$pre = "case when p.upc regexp '^[A-Za-z]+-[0-9]+-' then substring_index(p.upc,'-',2) when p.upc regexp '^[A-Za-z]+-' then substring_index(p.upc,'-',1) when p.upc regexp '^[A-Za-z]+[0-9]' then left(p.upc, length(p.upc) - length(regexp_replace(p.upc,'^[A-Za-z]+',''))) when p.upc='' then '(empty)' else '(other)' end";
$C = [
 'ru_ukr' => "pa.language_id=2 and pa.text<>'' and (d.name regexp '[іїєґІЇЄ]' or pa.text regexp '[іїєґ]')",
 'ru_empty' => "pa.language_id=2 and pa.text=''",
 'uk_empty' => "pa.language_id=3 and pa.text=''",
 'uk_noname' => "pa.language_id=3 and pa.text<>'' and (d.name is null or d.name='')",
 'uk_ru' => "pa.language_id=3 and pa.text regexp '[ыэъё]'",
];
$res = [];
foreach ($C as $k => $c) {
  $r = $db->query("select $pre pf, count(distinct p.product_id) n, count(distinct if(p.quantity>0,p.product_id,null)) q from oc_product p join oc_product_attribute pa on pa.product_id=p.product_id join oc_attribute a on a.attribute_id=pa.attribute_id left join oc_attribute_description d on d.attribute_id=pa.attribute_id and d.language_id=pa.language_id where p.status=1 and p.upc not like 'INT-%' and $c group by pf");
  while ($x = $r->fetch_assoc()) $res[$x['pf']][$k] = $x['n'] . '/' . $x['q']; }
$tot = []; $r = $db->query("select $pre pf, count(*) n, sum(quantity>0) q from oc_product p where p.status=1 and p.upc not like 'INT-%' group by pf");
while ($x = $r->fetch_assoc()) $tot[$x['pf']] = [$x['n'], $x['q']];
uksort($res, fn($a, $b) => ($tot[$b][0] ?? 0) <=> ($tot[$a][0] ?? 0));
printf("%-12s %11s  %-11s %-11s %-11s %-11s %-11s\n", 'prefix', 'cards/inst', ...array_keys($C));
foreach ($res as $pf => $v) { printf("%-12s %11s  ", $pf, implode('/', $tot[$pf] ?? ['?', '?'])); foreach (array_keys($C) as $k) printf("%-11s ", $v[$k] ?? '-'); echo "\n"; }
