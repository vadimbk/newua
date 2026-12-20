<?php
/**
 * Cleans supplier advertising out of the product descriptions that are already in the shop (rules: ../supplier_ads.tsv).
 *
 *   plan  <ls|prod> <dir>   read only: computes the new texts from the live rows, writes plan_<site>.json and review_<site>.tsv
 *   apply <ls|prod> <dir>   writes the plan in one transaction; stops before the first write when any live row differs from the plan
 *   check <ls|prod> <dir>   read only: every row must equal the plan and a repeated cleaning must change nothing
 */
require __DIR__ . '/../lib/supplier_ads.php';
ini_set('memory_limit', '2048M');
ini_set('pcre.backtrack_limit', '20000000');
list(, $cmd, $site, $dir) = array_pad($argv, 4, '');
if (!in_array($cmd, array('plan', 'apply', 'check'), true) || !in_array($site, array('ls', 'prod'), true) || !is_dir($dir)) {
    fwrite(STDERR, "usage: clean.php <plan|apply|check> <ls|prod> <dir>\n"); exit(2);
}
function stop($msg) { fwrite(STDERR, "STOP: $msg\n"); exit(1); }
require '/var/www/' . ($site === 'ls' ? 'ls.' : '') . 'radio-shop.com.ua/html/config.php';
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8mb4');
$table = DB_PREFIX . 'product_description';
$file = "$dir/plan_$site.json";

if ($cmd === 'plan') {
    $db->query('SET SESSION TRANSACTION READ ONLY');
    $plan = array(); $cards = array(); $by = array(); $empty = array(); $review = fopen("$dir/review_$site.tsv", 'w');
    $rows = $db->query("SELECT d.product_id, d.language_id, d.description, p.upc FROM $table d JOIN " . DB_PREFIX . "product p USING (product_id) WHERE d.language_id IN (2, 3) ORDER BY d.product_id, d.language_id", MYSQLI_USE_RESULT);
    foreach ($rows as $r) {
        $removed = array();
        $new = strip_supplier_ads($r['description'], supplier_ads_scope($r['upc']), $removed);
        if ($new === $r['description']) continue;
        $plan[] = array((int)$r['product_id'], (int)$r['language_id'], $r['description'], $new);
        $cards[$r['product_id']] = 1;
        $plain = trim(str_replace("\xC2\xA0", ' ', html_entity_decode(strip_tags(html_entity_decode($new, ENT_QUOTES, 'UTF-8')), ENT_QUOTES, 'UTF-8')));
        if ($plain === '') $empty[] = $r['product_id'] . '/' . $r['language_id'];
        foreach ($removed as $x) {
            $by[$x[0]][$r['product_id']] = 1;
            fwrite($review, $r['product_id'] . "\t" . $r['language_id'] . "\t" . $x[0] . "\t" . preg_replace('/\s+/', ' ', $x[1]) . "\n");
        }
    }
    $json = json_encode($plan, JSON_UNESCAPED_UNICODE);
    if ($json === false || file_put_contents($file, $json) !== strlen($json)) stop('plan file not written');
    echo "$site: rows ", count($plan), ', cards ', count($cards), ', left without text ', count($empty), ' ', implode(' ', $empty), "\n";
    foreach (supplier_ads_rules() as $r) echo '  ', $r['id'], ' ', isset($by[$r['id']]) ? count($by[$r['id']]) : 0, "\n";
    exit(0);
}

$plan = json_decode(file_get_contents($file), true);
if (!$plan) stop('no plan');
$get = $db->prepare("SELECT d.description, p.upc FROM $table d JOIN " . DB_PREFIX . "product p USING (product_id) WHERE d.product_id = ? AND d.language_id = ?");
$diff = array(); $again = array(); $want = $cmd === 'apply' ? 2 : 3;
foreach ($plan as $u) {
    $get->bind_param('ii', $u[0], $u[1]); $get->execute(); $row = $get->get_result()->fetch_assoc();
    if (!$row || $row['description'] !== $u[$want]) { $diff[] = $u[0] . '/' . $u[1]; continue; }
    if ($cmd === 'check' && strip_supplier_ads($row['description'], supplier_ads_scope($row['upc'])) !== $row['description']) $again[] = $u[0] . '/' . $u[1];
}
if ($diff) stop("$site: " . count($diff) . ' rows differ from the plan: ' . implode(' ', array_slice($diff, 0, 20)));
if ($cmd === 'check') {
    if ($again) stop('cleaning is not stable: ' . implode(' ', array_slice($again, 0, 20)));
    echo "$site: ", count($plan), " rows equal the plan, repeated cleaning changes nothing\n"; exit(0);
}
$backup = "$dir/backup_{$site}_" . date('Ymd_His') . '.json';
$json = json_encode($plan, JSON_UNESCAPED_UNICODE);
if ($json === false || file_put_contents($backup, $json) !== strlen($json)) stop('backup failed');
$upd = $db->prepare("UPDATE $table SET description = ? WHERE product_id = ? AND language_id = ? AND BINARY description = BINARY ?");
$db->begin_transaction();
foreach ($plan as $u) {
    $upd->bind_param('siis', $u[3], $u[0], $u[1], $u[2]); $upd->execute();
    if ($upd->affected_rows !== 1) { $db->rollback(); stop("rolled back, row changed meanwhile: {$u[0]}/{$u[1]}"); }
}
$db->commit();
echo "$site: written ", count($plan), " rows, backup $backup\n";
