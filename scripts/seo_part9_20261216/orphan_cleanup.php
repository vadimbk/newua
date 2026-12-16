<?php
// Remove rows that reference products which no longer exist in oc_product. Dry run by default; --apply writes.
// Usage: lsphp74 orphan_cleanup.php <config.php> [--apply]
$cfg = $argv[1]; $apply = in_array('--apply', $argv, true);
require $cfg;
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
echo "DB: ", DB_DATABASE, $apply ? " APPLY\n" : " DRY RUN\n";
$noprod = fn($col) => "not exists (select 1 from oc_product p where p.product_id = $col)";
$jobs = [
  ['oc_product_description',             $noprod('t.product_id')],
  ['oc_product_image',                   $noprod('t.product_id')],
  ['oc_product_to_category',             $noprod('t.product_id')],
  ['oc_product_to_store',                $noprod('t.product_id')],
  ['oc_product_to_layout',               $noprod('t.product_id')],
  ['oc_product_attribute',               $noprod('t.product_id')],
  ['oc_product_reward',                  $noprod('t.product_id')],
  ['oc_product_filter',                  $noprod('t.product_id')],
  ['oc_product_special',                 $noprod('t.product_id')],
  ['oc_product_discount',                $noprod('t.product_id')],
  ['oc_product_description_seo',         $noprod('t.product_id')],
  ['oc_ocfilter_option_value_to_product',$noprod('t.product_id')],
  ['oc_oct_blogarticle_related_product', $noprod('t.product_id')],
  ['oc_review',                          $noprod('t.product_id')],
  ['oc_product_related',                 '(' . $noprod('t.product_id') . ' or ' . $noprod('t.related_id') . ')'],
  ['oc_seo_url',  "t.query like 'product_id=%' and not exists (select 1 from oc_product p where concat('product_id=', p.product_id) = t.query)"],
  ['oc_url_alias',"t.query like 'product_id=%' and not exists (select 1 from oc_product p where concat('product_id=', p.product_id) = t.query)"],
];
if ($apply) $db->begin_transaction();
try {
  foreach ($jobs as [$t, $w]) {
    $n = $db->query("select count(*) from $t t where $w")->fetch_row()[0];
    if ($apply && $n) { if (!$db->query("delete t from $t t where $w")) throw new RuntimeException("$t: " . $db->error); $d = $db->affected_rows; }
    printf("%-40s %6d%s\n", $t, $n, $apply ? "  deleted=" . ($d ?? 0) : '');
    unset($d);
  }
  if ($apply) { $db->commit(); echo "COMMIT\n"; }
} catch (Throwable $e) { if ($apply) $db->rollback(); echo "ROLLBACK: ", $e->getMessage(), "\n"; exit(1); }
