<?php
// Purge LSCache entries whose URL key (in the entry header) equals one of the paths of pages with the meta template.
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db('/var/www/ls.radio-shop.com.ua/html/config.php');
$kw = []; $r = $db->query("select substring(query,13), language_id, keyword from oc_seo_url where query like 'category_id=%'"); while ($x = $r->fetch_row()) $kw[$x[0]][$x[1]] = $x[2];
$paths = [];
$r = $db->query("select distinct category_id from oc_category_description where meta_description like '%30 000 радиотехнических товаров%' or category_id in (359,477,361,77)");
while ($x = $r->fetch_row()) { if (isset($kw[$x[0]][2])) $paths['/' . $kw[$x[0]][2]] = 1; if (isset($kw[$x[0]][3])) $paths['/uk/' . $kw[$x[0]][3]] = 1; }
$r = $db->query("select distinct p.category_id, p.params from oc_ocfilter_page p join oc_ocfilter_page_description d using(ocfilter_page_id) where d.meta_description like '%30 000 радиотехнических товаров%'");
while ($x = $r->fetch_row()) { if (isset($kw[$x[0]][2])) $paths['/' . $kw[$x[0]][2] . '/' . $x[1]] = 1; if (isset($kw[$x[0]][3])) $paths['/uk/' . $kw[$x[0]][3] . '/' . $x[1]] = 1; }
if (getenv("DUMP")) { echo implode("\n", array_keys($paths)), "\n"; exit; }
$apply = in_array('--apply', $argv, true); $del = 0; $n = 0;
$it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator('/var/www/ls.radio-shop.com.ua/cache', FilesystemIterator::SKIP_DOTS));
foreach ($it as $f) {
  if (!$f->isFile() || $f->getFilename() === '.cm.log') continue; $n++;
  $h = (string)file_get_contents($f->getPathname(), false, null, 0, 400);
  if (!preg_match('~(/[a-z0-9/_\-]*?)(?:5201|\?)~', substr($h, 36), $m)) continue;
  if (isset($paths[$m[1]])) { $del++; if ($apply) unlink($f->getPathname()); }
}
echo "paths=", count($paths), " entries=$n matched=$del", $apply ? " deleted\n" : " (dry)\n";
