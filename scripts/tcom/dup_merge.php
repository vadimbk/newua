<?php
// Retire a duplicate product card in favour of the main one.
// The duplicate is disabled (status 0, quantity 0), its supplier code is cleared (so stock sync and the importer
// stop treating it as the card of that code), and its SEO keywords move to oc_seo_url_generator_redirects
// pointing at the main card: the storefront answers the old address with 301 to the main card
// (storage/modification/catalog/controller/startup/seo_url.php, SEO URL Generator branch).
// Journal of every old value in <dir>; --rollback=<journal> restores it.
// Usage: lsphp74 dup_merge.php --db=ls|prod --dup=<id> --main=<id> --dir=<journal dir> [--apply]
//        lsphp74 dup_merge.php --db=ls|prod --rollback=<journal.json> [--apply]
$o = getopt('', ['db:', 'dup:', 'main:', 'dir:', 'apply', 'rollback:']);
$db = $o['db'] ?? '';
if (!in_array($db, ['ls', 'prod'], true)) exit("usage: see header\n");
$cfg = $db === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php';
$s = file_get_contents($cfg);
preg_match_all("/define\('(DB_\w+)',\s*'([^']*)'/", $s, $mm);
$d = array_combine($mm[1], $mm[2]);
$m = new mysqli($d['DB_HOSTNAME'], $d['DB_USERNAME'], $d['DB_PASSWORD'], $d['DB_DATABASE']);
$m->set_charset('utf8mb4');
$P = $d['DB_PREFIX'];
$apply = isset($o['apply']);

function q($m, $sql) { $r = $m->query($sql); if (!$r) throw new Exception($m->error . " in $sql"); return $r; }

if (isset($o['rollback'])) {
    $j = json_decode(file_get_contents($o['rollback']), true);
    $dup = (int)$j['dup'];
    echo "rollback dup=$dup main={$j['main']}\n";
    if (!$apply) exit("dry run, add --apply\n");
    $m->begin_transaction();
    $p = $j['product'];
    q($m, "UPDATE {$P}product SET status=" . (int)$p['status'] . ", quantity=" . (int)$p['quantity'] . ", upc='" . $m->real_escape_string($p['upc']) . "' WHERE product_id=$dup");
    foreach ($j['seo_url'] as $r) {
        q($m, "INSERT INTO {$P}seo_url (seo_url_id, store_id, language_id, query, keyword) VALUES (" . (int)$r['seo_url_id'] . ", " . (int)$r['store_id'] . ", " . (int)$r['language_id'] . ", '" . $m->real_escape_string($r['query']) . "', '" . $m->real_escape_string($r['keyword']) . "')");
    }
    foreach ($j['redirect_ids'] as $id) q($m, "DELETE FROM {$P}seo_url_generator_redirects WHERE seo_url_id=" . (int)$id);
    $m->commit();
    exit("restored\n");
}

$dup = (int)($o['dup'] ?? 0);
$main = (int)($o['main'] ?? 0);
$dir = rtrim($o['dir'] ?? '', '/');
if (!$dup || !$main || $dup === $main || !$dir) exit("usage: see header\n");
$p = q($m, "SELECT product_id, status, quantity, upc FROM {$P}product WHERE product_id=$dup")->fetch_assoc();
$pm = q($m, "SELECT product_id, status FROM {$P}product WHERE product_id=$main")->fetch_assoc();
if (!$p || !$pm) exit("product missing\n");
$seo = q($m, "SELECT * FROM {$P}seo_url WHERE query='product_id=$dup'")->fetch_all(MYSQLI_ASSOC);
$mainkw = [];
foreach (q($m, "SELECT language_id, keyword FROM {$P}seo_url WHERE query='product_id=$main'") as $r) $mainkw[$r['language_id']] = $r['keyword'];
$orders = q($m, "SELECT COUNT(*) c FROM {$P}order_product WHERE product_id=$dup")->fetch_assoc()['c'];
echo "dup $dup: status={$p['status']} qty={$p['quantity']} upc={$p['upc']} orders=$orders keywords=" . count($seo) . "\n";
foreach ($seo as $r) echo "  lang {$r['language_id']} {$r['keyword']} -> product_id=$main\n";
echo "main $main: status={$pm['status']}\n";
if (!$apply) exit("dry run, add --apply\n");

@mkdir($dir, 0775, true);
$journal = "$dir/dup_merge_{$db}_{$dup}_" . date('Ymd_His') . '.json';
$m->begin_transaction();
q($m, "UPDATE {$P}product SET status=0, quantity=0, upc='' WHERE product_id=$dup");
$rid = [];
foreach ($seo as $r) {
    q($m, "DELETE FROM {$P}seo_url WHERE seo_url_id=" . (int)$r['seo_url_id']);
    q($m, "INSERT INTO {$P}seo_url_generator_redirects (store_id, language_id, seo_url_old, seo_url_actual, query) VALUES ("
        . (int)$r['store_id'] . ", " . (int)$r['language_id'] . ", '" . $m->real_escape_string($r['keyword']) . "', '"
        . $m->real_escape_string($mainkw[$r['language_id']] ?? '') . "', 'product_id=$main')");
    $rid[] = $m->insert_id;
}
file_put_contents($journal, json_encode(['dup' => $dup, 'main' => $main, 'product' => $p, 'seo_url' => $seo, 'redirect_ids' => $rid], JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
$m->commit();
echo "done, journal $journal\n";
