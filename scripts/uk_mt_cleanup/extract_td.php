<?php
// Owner order 2026-12-19: clean machine translation in spec tables of UK product descriptions (language 3).
// Read-only. Collects unique Cyrillic UK <td> texts with the RU cell at the same position (only when RU and UK
// have the same number of cells) and writes <out_dir>/td_cells.tsv: id, uses, plain(1 = no inner tags), uk, ru.
// Usage: php extract_td.php <config.php> <out_dir>
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
require __DIR__ . '/common.php';
[$cfg, $out] = [$argv[1], rtrim($argv[2], '/')];
$db = blog_db($cfg); $db->query("SET SESSION TRANSACTION READ ONLY");
$r = $db->query("select b.product_id, a.description, b.description from oc_product_description b left join oc_product_description a on a.product_id=b.product_id and a.language_id=2 where b.language_id=3");
$u = []; $prods = 0;
while ($y = $r->fetch_row()) {
  $uk = td_list(blog_render($y[2])); if (!$uk) continue; $prods++;
  $ru = td_list(blog_render((string)$y[1])); $pair = count($ru) === count($uk);
  foreach ($uk as $i => [$t, $plain]) {
    if (!preg_match('/\p{Cyrillic}/u', $t)) continue;
    if (!isset($u[$t])) $u[$t] = ['n' => 0, 'plain' => 1, 'ru' => []];
    $u[$t]['n']++; if (!$plain) $u[$t]['plain'] = 0;
    if ($pair && $ru[$i][0] !== '') $u[$t]['ru'][$ru[$i][0]] = ($u[$t]['ru'][$ru[$i][0]] ?? 0) + 1;
  }
}
$f = fopen("$out/td_cells.tsv", 'w'); fwrite($f, "id\tuses\tplain\tuk\tru\n"); $id = 0; $np = 0;
foreach ($u as $t => $x) { arsort($x['ru']); $ru = (string)key($x['ru']); $id++; $np += !$x['plain'];
  fwrite($f, "$id\t{$x['n']}\t{$x['plain']}\t" . tsv1($t) . "\t" . tsv1($ru) . "\n"); }
fclose($f);
echo "products $prods, unique cells $id, with inner tags $np\n";
