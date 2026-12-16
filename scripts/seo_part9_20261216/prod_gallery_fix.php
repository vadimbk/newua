<?php
// Gallery fixes replayed from ls: split the shared RTF gallery file of products 630/2269, drop the duplicate ST-5601 row.
// Usage: lsphp74 prod_gallery_fix.php <config.php> [--apply]
$cfg = $argv[1]; $apply = in_array('--apply', $argv, true);
require $cfg;
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
echo "DB: ", DB_DATABASE, $apply ? " APPLY\n" : " DRY RUN\n";
$jobs = [
  ["update oc_product_image set image='data/led/korpusa/rtf-5010-2.jpg' where product_id=630 and image like 'data/led/korpusa/korpus plastic D=5%RTF-50102.jpg'", "select count(*) from oc_product_image where product_id=630 and image like 'data/led/korpusa/korpus plastic D=5%RTF-50102.jpg'"],
  ["update oc_product_image set image='data/led/korpusa/rtf-5020-2.jpg' where product_id=2269 and image like 'data/led/korpusa/korpus plastic D=5%RTF-50102.jpg'", "select count(*) from oc_product_image where product_id=2269 and image like 'data/led/korpusa/korpus plastic D=5%RTF-50102.jpg'"],
  ["delete from oc_product_image where product_id=871615 and image='catalog/products/2017/10/212216/Pro\\'sKit ST-5601..jpg'", "select count(*) from oc_product_image where product_id=871615 and image='catalog/products/2017/10/212216/Pro\\'sKit ST-5601..jpg'"],
];
if ($apply) $db->begin_transaction();
foreach ($jobs as [$w, $c]) {
  $n = $db->query($c)->fetch_row()[0];
  echo "match $n: ", substr($w, 0, 70), "\n";
  if ($n != 1) { if ($apply) $db->rollback(); die("expected exactly 1 row\n"); }
  if ($apply) { $db->query($w); echo "  affected ", $db->affected_rows, "\n"; }
}
if ($apply) { $db->commit(); echo "COMMIT\n"; }
