<?php
// Usage: langchk.php <ls|prod> ID... ; flags RU-only letters in UK fields and UK-only letters in RU fields (name, description, meta, attributes)
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$cfg = $argv[1] === 'ls' ? '/var/www/ls.radio-shop.com.ua/html/config.php' : '/var/www/radio-shop.com.ua/html/config.php';
$db = blog_db($cfg); $db->query("SET SESSION TRANSACTION READ ONLY");
$ru = '/[\x{044B}\x{044D}\x{044A}\x{0451}\x{042B}\x{042D}]/u'; $uk = '/[\x{0456}\x{0457}\x{0454}\x{0491}\x{0406}\x{0407}\x{0404}]/u';
function clean($t) { return preg_replace('/\s+/u', ' ', strip_tags(html_entity_decode(html_entity_decode($t, ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8'))); }
function hits($re, $t) { preg_match_all('/\S*' . substr($re, 1, -2) . '\S*/u', $t, $m); return array_slice(array_unique($m[0]), 0, 6); }
foreach (array_slice($argv, 2) as $id) {
  $id = intval($id); $bad = [];
  foreach ([2 => $uk, 3 => $ru] as $l => $re) {
    $d = $db->query("select name, description, meta_title, meta_description from oc_product_description where product_id=$id and language_id=$l")->fetch_assoc();
    if (!$d) { $bad[] = "L$l missing"; continue; }
    foreach ($d as $f => $v) { $h = hits($re, clean($v)); if ($h) $bad[] = "L$l $f: " . implode(' ', $h); }
    $r = $db->query("select ad.name, pa.text from oc_product_attribute pa join oc_attribute_description ad on ad.attribute_id=pa.attribute_id and ad.language_id=$l where pa.product_id=$id and pa.language_id=$l");
    while ($y = $r->fetch_row()) { $h = hits($re, clean($y[0] . ' = ' . $y[1])); if ($h) $bad[] = "L$l attr {$y[0]}: " . implode(' ', $h); }
  }
  echo "$id " . ($bad ? "BAD\n  " . implode("\n  ", $bad) : 'ok') . "\n";
}
