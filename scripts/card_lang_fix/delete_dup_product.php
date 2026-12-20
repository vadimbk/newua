<?php
/**
 * Deletes a duplicate product card (owner's order 2026-12-20: SIGLENT SDG2042X 7788844, keeper 892201). Both cards must share the upc and the
 * duplicate must have no orders, returns or reviews. Its SEO keywords become 301 redirects to the keeper (SEO URL Generator table, as
 * scripts/masterclub/mc_dups.php does). Rows of every live table that holds the product are saved first; the *_bak_* copies and the
 * assistant bot index are left alone. One transaction.
 * Usage: lsphp74 delete_dup_product.php <site root> <dup id> <keeper id> [--apply]
 */
$root = rtrim($argv[1] ?? '', '/'); $dup = (int)($argv[2] ?? 0); $keep = (int)($argv[3] ?? 0); $apply = in_array('--apply', $argv, true);
if (!is_file("$root/html/config.php") || !$dup || !$keep) { fwrite(STDERR, "usage: delete_dup_product.php <site root> <dup> <keeper> [--apply]\n"); exit(2); }
require "$root/html/config.php";
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $db->set_charset('utf8mb4');
$fail = function ($s) use ($db) { $db->rollback(); fwrite(STDERR, "STOP: $s\n"); exit(1); };
$db->begin_transaction();
$d = $db->query("SELECT product_id, upc FROM oc_product WHERE product_id = $dup FOR UPDATE")->fetch_assoc();
$k = $db->query("SELECT product_id, upc, status FROM oc_product WHERE product_id = $keep FOR UPDATE")->fetch_assoc();
if (!$d) { $db->rollback(); echo "$dup is already deleted\n"; exit(0); }
if (!$k || $k['status'] != 1 || trim($k['upc']) === '' || trim($d['upc']) !== trim($k['upc'])) $fail('keeper missing, disabled or another upc');
foreach (array('oc_order_product', 'oc_return', 'oc_review') as $t) if ($db->query("SELECT COUNT(*) FROM $t WHERE product_id = $dup")->fetch_row()[0]) $fail("$dup is in $t");
$tables = array();
foreach ($db->query("SELECT table_name t, column_name c FROM information_schema.columns WHERE table_schema = DATABASE() AND column_name IN ('product_id', 'related_id') AND table_name LIKE 'oc\\_%' AND table_name NOT LIKE '%\\_bak%' AND table_name NOT LIKE 'oc\\_order%'") as $r) {
    $rows = $db->query("SELECT * FROM `{$r['t']}` WHERE `{$r['c']}` = $dup")->fetch_all(MYSQLI_ASSOC);
    if ($rows) $tables[] = array($r['t'], $r['c'], $rows);
}
$seo = $db->query("SELECT * FROM oc_seo_url WHERE query = 'product_id=$dup'")->fetch_all(MYSQLI_ASSOC);
$kseo = array(); foreach ($db->query("SELECT store_id, language_id, keyword FROM oc_seo_url WHERE query = 'product_id=$keep'") as $s) $kseo[$s['store_id']][$s['language_id']] = $s['keyword'];
foreach ($tables as $t) echo "  {$t[0]}.{$t[1]}: ", count($t[2]), "\n";
foreach ($seo as $s) { if (empty($kseo[$s['store_id']][$s['language_id']])) $fail("keeper has no keyword for language {$s['language_id']}"); echo "  redirect {$s['keyword']} -> {$kseo[$s['store_id']][$s['language_id']]}\n"; }
if (!$apply) { $db->rollback(); exit(0); }
$b = '/var/www/radio-shop.com.ua/save/delete_dup_' . DB_DATABASE . "_{$dup}_" . date('Ymd_His') . '.json'; $j = json_encode(array('tables' => $tables, 'seo_url' => $seo), JSON_UNESCAPED_UNICODE);
if (!$j || file_put_contents($b, $j) !== strlen($j)) $fail('backup');
foreach ($seo as $s) {
    $old = $db->real_escape_string($s['keyword']); $new = $db->real_escape_string($kseo[$s['store_id']][$s['language_id']]);
    if ($db->query("SELECT 1 FROM oc_seo_url_generator_redirects WHERE seo_url_old = '$old' AND store_id = " . (int)$s['store_id'])->num_rows) $fail("redirect for $old exists");
    if (!$db->query("INSERT INTO oc_seo_url_generator_redirects SET store_id = " . (int)$s['store_id'] . ", language_id = " . (int)$s['language_id'] . ", seo_url_old = '$old', seo_url_actual = '$new', query = 'product_id=$keep'")) $fail($db->error);
}
foreach ($tables as $t) if (!$db->query("DELETE FROM `{$t[0]}` WHERE `{$t[1]}` = $dup") || $db->affected_rows !== count($t[2])) $fail("delete {$t[0]}");
if (!$db->query("DELETE FROM oc_seo_url WHERE query = 'product_id=$dup'") || $db->affected_rows !== count($seo)) $fail('delete seo_url');
$db->commit(); echo "deleted $dup, backup $b\n";
