<?php
// 872447 (BOSCH GLM 50, 0601072200) shared the UK slug with 872448 (GLM 50 C), so its UK page never opened. 872447 gets its own slug;
// the old slug stays with 872448, therefore no 301. Usage: lsphp74 fix_slug_872447.php <ls|prod> [--apply]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$site = $argv[1]; $apply = in_array('--apply', $argv, true);
if (!in_array($site, ['ls', 'prod'], true)) { fwrite(STDERR, "site?\n"); exit(1); }
$db = blog_db($site === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$old = 'lazernyj-dalnomer-50-m-bosch'; $new = 'lazernyj-dalekomir-50-m-bosch-0601072200';
$row = $db->query("select * from oc_seo_url where query='product_id=872447' and language_id=3")->fetch_assoc();
if ($row['keyword'] === $new) { echo "$site: already done\n"; exit(0); }
if ($row['keyword'] !== $old) { fwrite(STDERR, "unexpected slug {$row['keyword']}\n"); exit(1); }
if ($db->query("select 1 from oc_seo_url where keyword='$new'")->num_rows) { fwrite(STDERR, "new slug is taken\n"); exit(1); }
echo "$site: {$row['seo_url_id']} $old -> $new\n"; if (!$apply) { echo "dry-run\n"; exit(0); }
$bf = "/var/www/radio-shop.com.ua/save/slug_872447_{$site}_before_" . date('Ymd_His') . '.json';
if (!file_put_contents($bf, json_encode($row))) { fwrite(STDERR, "backup failed\n"); exit(1); }
$db->query("update oc_seo_url set keyword='$new' where seo_url_id={$row['seo_url_id']} and keyword='$old'");
echo "written {$db->affected_rows}, backup $bf\n";
