<?php // usage: override.php <dry_ls file> ; adds current ls values of fields changed since export to data/override.json (they win over our translation)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db('/var/www/ls.radio-shop.com.ua/html/config.php'); $db->query("SET SESSION TRANSACTION READ ONLY");
$fn = __DIR__ . '/data/override.json'; $O = file_exists($fn) ? json_decode(file_get_contents($fn), true) : [];
preg_match_all('~skip (\d+)/(\d) (name|meta_title|meta_description|description) changed~', file_get_contents($argv[1]), $m, PREG_SET_ORDER);
foreach ($m as [, $p, $l, $f]) { $c = $db->query("select $f from oc_product_description where product_id=$p and language_id=$l")->fetch_row()[0];
  if ($f === 'description') { if (in_array((int)$p, [7810858, 7810866], true)) { echo "left to the tcom session: $p\n"; continue; } $c = blog_render($c); if (strpos($c, 'ls.radio-shop') !== false) { echo "staging url in $p\n"; continue; } }
  if (trim($c) === '' || preg_match($l == 2 ? '/[іїєґ]/ui' : '/[ыэъё]/ui', $f === 'description' ? strip_tags($c) : $c)) { echo "not taken $p/$l $f: $c\n"; continue; } $O["$p/$l"][$f] = $c; }
file_put_contents($fn, json_encode($O, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); echo 'override cards ', count($O), "\n";
