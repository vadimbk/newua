<?php
// Duplicate SEO slugs (same store, language, keyword): who shares them. Read-only. Usage: lsphp74 slug_dups.php <ls|prod> > file.tsv
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$db = blog_db($argv[1] === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$db->query("SET SESSION TRANSACTION READ ONLY");
$q = $db->query("select s.* from oc_seo_url s join (select store_id,language_id,keyword from oc_seo_url where keyword<>'' group by 1,2,3 having count(*)>1) x using(store_id,language_id,keyword) order by s.language_id,s.keyword,s.seo_url_id");
while ($r = $q->fetch_assoc()) {
  $i = '';
  if (preg_match('~^product_id=(\d+)$~', $r['query'], $m)) {
    $p = $db->query("select p.status,p.quantity,p.viewed,p.upc,d.name from oc_product p left join oc_product_description d on d.product_id=p.product_id and d.language_id={$r['language_id']} where p.product_id={$m[1]}")->fetch_assoc();
    $o = $db->query("select keyword from oc_seo_url where query='{$r['query']}' and language_id=" . (5 - $r['language_id']))->fetch_row();
    $i = $p ? "st={$p['status']} q={$p['quantity']} v={$p['viewed']} {$p['upc']} | {$p['name']} | other: " . ($o[0] ?? '-') : 'NO SUCH PRODUCT';
  }
  echo "{$r['language_id']}\t{$r['keyword']}\t{$r['seo_url_id']}\t{$r['query']}\t$i\n";
}
