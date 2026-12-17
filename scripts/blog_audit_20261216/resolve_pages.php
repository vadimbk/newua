<?php
// Resolve storefront paths (category[/ocfilter params]) to category_id / ocfilter_page_id. Input: TSV with path in column 1.
// Output: path <TAB> type <TAB> id <TAB> current RU name/H1 <TAB> default_meta
require __DIR__ . '/lib.php';
$db = blog_db($argv[1]);
$cat = []; $r = $db->query("select keyword, substring(query,13) from oc_seo_url where query like 'category_id=%'"); while ($x = $r->fetch_row()) $cat[mb_strtolower($x[0])] = (int)$x[1];
foreach (file($argv[2]) as $line) {
  $path = explode("\t", rtrim($line, "\n"))[0];
  if ($path === '-' || $path === '') { echo "$path\tNONE\n"; continue; }
  $segs = array_values(array_filter(explode('/', $path), 'strlen'));
  $cid = 0; $i = 0;
  while ($i < count($segs) && isset($cat[mb_strtolower($segs[$i])])) { $cid = $cat[mb_strtolower($segs[$i])]; $i++; }
  $params = implode('/', array_slice($segs, $i));
  if (!$cid) { echo "$path\tNOCAT\n"; continue; }
  if ($params === '') {
    $x = $db->query("select name, default_meta from oc_category_description where category_id=$cid and language_id=2")->fetch_row();
    echo "$path\tcategory\t$cid\t" . html_entity_decode($x[0]) . "\t$x[1]\n"; continue;
  }
  $p = $db->real_escape_string($params);
  $x = $db->query("select p.ocfilter_page_id, d.title, d.default_meta, p.status from oc_ocfilter_page p join oc_ocfilter_page_description d on d.ocfilter_page_id=p.ocfilter_page_id and d.language_id=2 where p.category_id=$cid and p.params='$p'")->fetch_row();
  if ($x) echo "$path\tocfilter\t$x[0]\t" . html_entity_decode($x[1]) . "\t$x[2]\tstatus=$x[3]\n";
  else echo "$path\tNOPAGE\tcat=$cid params=$params\n";
}
