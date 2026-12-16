<?php
// Propose a replacement for each broken href: product by model token, category by slug/name, else unlink.
require '/var/www/ls.radio-shop.com.ua/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$prods = []; $r = $db->query("select p.product_id, upper(pd.name) n from oc_product p join oc_product_description pd on pd.product_id=p.product_id and pd.language_id=2 where p.status=1");
while ($x = $r->fetch_row()) $prods[$x[0]] = $x[1];
$kw = []; $r = $db->query("select query, language_id, keyword from oc_seo_url where store_id=0");
while ($x = $r->fetch_row()) $kw[$x[0]][$x[1]] = $x[2];
$cats = []; $r = $db->query("select c.category_id, lower(cd.name) from oc_category c join oc_category_description cd on cd.category_id=c.category_id and cd.language_id=2 where c.status=1");
while ($x = $r->fetch_row()) $cats[$x[0]] = $x[1];
$url = function ($query, $lang) use ($kw) { $k = $kw[$query][$lang] ?? $kw[$query][2] ?? null; return $k ? ($lang == 3 ? "/uk/$k" : "/$k") : null; };
foreach (file($argv[1]) as $line) {
  [$href, $n, $langs, $texts] = array_slice(explode("\t", rtrim($line, "\n")), 0, 4);
  $lang = (strpos($href, '/uk/') !== false || $langs === '3') ? 3 : 2;
  $slug = strtolower(preg_replace('~[?#].*$~', '', $href));
  $hay = strtoupper($texts . ' ' . str_replace(['-', '/'], ' ', $slug));
  $res = 'UNLINK'; $why = 'no match';
  preg_match_all('~\b([A-Z]{1,5}[- ]?\d{2,5}[A-Z]{0,5}\d?)\b~', $hay, $m);
  $tokens = array_unique(array_filter($m[1], fn($t) => !preg_match('~^(UK|SMD|USB|AC|V|W|KVA|VA)\b~', $t) && strlen($t) >= 4));
  foreach ($tokens as $t) {
    $tn = str_replace([' ', '-'], '', $t);
    $hits = array_keys(array_filter($prods, fn($name) => strpos(str_replace([' ', '-'], '', $name), $tn) !== false));
    if (count($hits) === 1) { $u = $url('product_id=' . $hits[0], $lang); if ($u) { $res = $u; $why = "product {$hits[0]} by $t: " . mb_substr($prods[$hits[0]], 0, 50); break; } }
    elseif (count($hits) > 1 && count($hits) <= 4) { $why = "ambiguous $t: " . implode(',', $hits); }
  }
  echo implode("\t", [$href, $n, $lang, $res, $why, mb_substr($texts, 0, 60)]), "\n";
}
