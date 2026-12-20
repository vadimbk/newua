<?php
// 40 product slugs shared by 85 products (2026-12-20): the product that opens keeps the slug, the other 45 rows get their own.
// No 301: every old slug stays the valid address of its remaining product.
// Usage: lsphp74 fix_slug_dups.php <ls|prod> [--apply] ; writes data/slug_check_<site>.tsv (lang, slug, product) for slug_verify.py
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$site = $argv[1]; $apply = in_array('--apply', $argv, true);
if (!in_array($site, ['ls', 'prod'], true)) { fwrite(STDERR, "site?\n"); exit(1); }
$db = blog_db($site === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$OWN = [ // "product/lang" => slug, where the shared slug belongs to another model
  '7793515/2' => 'krug-shlifovalnyj-samozacepnoj-8-otverstij-ninja-125-mm-r60-v-65v806',
  '7793515/3' => 'kolo-shlifuvalne-samozachepne-8-otvoriv-ninja-125-mm-r60-v-65v806',
  '7788844/2' => 'generator-signalov-siglent-sdg2042x-1',
  '903878/3' => 'komplekt-vykrutkovyh-nasadok-torx-t30-1-4-25mm-s2-up-2sht-storm-intertool-vt-0226',
  '903876/3' => 'komplekt-vykrutkovyh-nasadok-ph2-1-4-90mm-s2-up-2sht-storm-intertool-vt-0224',
  '903776/3' => 'rozgaluzhuvach-povitrya-1-4-na-3-vyhody-w-podibnyj-z-shvydkoroz-yemnymy-z-yednannyamy-10-bar-intertool-pt-1853',
  '902346/3' => 'verstat-dyskopravnyj-13-22-380b-airkraft-rsm-1',
  '876649/3' => 'standartnoe-sverlo-sds-plus-makita-d-00088',
];
$KEEP = ['2|zhalo-902-i-yihua' => 7793514, '3|zhalo-902-i-yihua' => 7793514]; // rightful owner is not the first row
$G = [];
$q = $db->query("select s.*, p.upc from oc_seo_url s join (select store_id,language_id,keyword from oc_seo_url where keyword<>'' group by 1,2,3 having count(*)>1) x using(store_id,language_id,keyword) join oc_product p on s.query=concat('product_id=',p.product_id) order by s.seo_url_id");
while ($r = $q->fetch_assoc()) $G[$r['language_id'] . '|' . $r['keyword']][] = $r;
$up = []; $seen = []; $chk = [];
foreach ($G as $g => $rows) {
  $keep = $KEEP[$g] ?? (int)substr($rows[0]['query'], 11);
  foreach ($rows as $r) {
    $p = (int)substr($r['query'], 11); $l = $r['language_id'];
    if ($p === $keep) { $chk[] = "$l\t{$r['keyword']}\t$p"; continue; }
    $new = $OWN["$p/$l"] ?? null;
    if ($new === null) {
      if (!preg_match('~^B-([0-9A-Z]{10})$~', $r['upc'], $m)) { fwrite(STDERR, "no rule for $p/$l upc {$r['upc']}\n"); exit(1); }
      $new = $r['keyword'] . '-' . strtolower($m[1]);
    }
    if (!preg_match('~^[a-z0-9-]{5,255}$~', $new) || isset($seen[$new]) || $db->query("select 1 from oc_seo_url where keyword='$new'")->num_rows) { fwrite(STDERR, "bad or taken slug $new\n"); exit(1); }
    $seen[$new] = 1; $up[] = [$r, $new]; $chk[] = "$l\t$new\t$p";
  }
}
echo "$site: groups " . count($G) . ', rows to change ' . count($up) . "\n";
if (!$apply || !$up) { foreach ($up as [$r, $n]) echo "  {$r['query']}/{$r['language_id']} $n\n"; exit(0); }
$bf = "/var/www/radio-shop.com.ua/save/slug_dups_{$site}_before_" . date('Ymd_His') . '.json';
if (!file_put_contents($bf, json_encode(array_column($up, 0), JSON_PRETTY_PRINT))) { fwrite(STDERR, "backup failed\n"); exit(1); }
file_put_contents(__DIR__ . "/data/slug_check_$site.tsv", implode("\n", $chk) . "\n");
$db->begin_transaction();
foreach ($up as [$r, $n]) {
  $db->query("update oc_seo_url set keyword='$n' where seo_url_id={$r['seo_url_id']} and query='{$r['query']}' and keyword='{$r['keyword']}'");
  if ($db->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "row {$r['seo_url_id']}: rolled back\n"); exit(1); }
}
$db->commit(); echo "written, backup $bf\n";
