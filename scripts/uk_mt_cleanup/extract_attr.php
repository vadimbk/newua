<?php
// Owner order 2026-12-19: clean machine translation in UK attribute values (language 3) of cards outside
// INT-/GI-/BOC- (those were rebuilt from feeds the same day). Read-only. Writes <out_dir>/attr_values.tsv:
// id, uses, uk, ru (RU value of the same product+attribute, most frequent), attribute name (RU).
// Usage: php extract_attr.php <config.php> <out_dir>
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require __DIR__ . '/common.php';
[$cfg, $out] = [$argv[1], rtrim($argv[2], '/')];
$db = blog_db($cfg); $db->query("SET SESSION TRANSACTION READ ONLY");
$r = $db->query("select u.text, r.text, n.name from oc_product_attribute u join oc_product p on p.product_id=u.product_id
  left join oc_product_attribute r on r.product_id=u.product_id and r.attribute_id=u.attribute_id and r.language_id=2
  left join oc_attribute_description n on n.attribute_id=u.attribute_id and n.language_id=2
  where u.language_id=3 and u.text<>'' and p.upc not like 'INT-%' and p.upc not like 'GI-%' and p.upc not like 'BOC-%'");
$u = [];
while ($y = $r->fetch_row()) {
  $t = trim(html_entity_decode($y[0], ENT_QUOTES, 'UTF-8')); if (!preg_match('/\p{Cyrillic}/u', $t)) continue;
  if (!isset($u[$t])) $u[$t] = ['n' => 0, 'ru' => [], 'a' => []];
  $u[$t]['n']++; $ru = trim(html_entity_decode((string)$y[1], ENT_QUOTES, 'UTF-8'));
  if ($ru !== '') $u[$t]['ru'][$ru] = ($u[$t]['ru'][$ru] ?? 0) + 1;
  $a = trim(html_entity_decode((string)$y[2], ENT_QUOTES, 'UTF-8')); $u[$t]['a'][$a] = ($u[$t]['a'][$a] ?? 0) + 1;
}
$f = fopen("$out/attr_values.tsv", 'w'); fwrite($f, "id\tuses\tuk\tru\tattr\n"); $id = 0;
foreach ($u as $t => $x) { arsort($x['ru']); arsort($x['a']); $id++;
  fwrite($f, "$id\t{$x['n']}\t" . tsv1($t) . "\t" . tsv1((string)key($x['ru'])) . "\t" . tsv1((string)key($x['a'])) . "\n"); }
fclose($f); echo "unique values $id\n";
