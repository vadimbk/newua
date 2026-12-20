<?php
/**
 * Daily Masterclub price floor on a site (Vadym 2026-12-20: "add a daily cron", prod).
 *
 *   1. mc_fetch.py             download price500/price2000.xls + mc500.xml when they changed
 *   2. mc_price_floor.php      build the feed (site price raised to Ts2000 x 1.4, never lowered)
 *   3. DMPRO profile           run through its cron link (token), only when the feed has rows
 *   4. verify                  every feed price is in oc_product
 * Any failure = a letter to the managers (scripts/lib/fail_mail.php, Vadym 2026-12-20).
 * Exit code 0 = ok or nothing to do, 1 = error (details in the log). Run dir: <base>/runs/daily_<db>_<ts>/.
 *
 * Usage (lsphp74, from the repo root):
 *   php scripts/masterclub/mc_floor_daily.php run --config=/var/www/radio-shop.com.ua/html/config.php --base=save/masterclub
 *       --host=radio-shop.com.ua --token=mc-floor-19122026 [--port=443] [--dry-run]
 * --dry-run builds the feed and stops before DMPRO.
 */
require __DIR__ . '/../lib/import_common.php';

error_reporting(E_ALL);
$o = opts();
if ($o['_cmd'] !== 'run') fail('usage: run --config=... --base=... --host=... --token=... [--port=443] [--dry-run]');
$config = need($o, 'config');
if (!isset($o['child'])) {                                       // run the work as a child, so that every kind of failure is seen
    $args = implode(' ', array_map('escapeshellarg', array_slice($argv, 1)));
    exec(escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg(__FILE__) . " $args --child 2>&1", $out, $rc);
    echo implode("\n", $out), "\n";
    if ($rc !== 0 || preg_grep('/\bERROR\b/', $out)) {            // a source that was not refreshed is a failure too
        require __DIR__ . '/../lib/fail_mail.php';
        fail_mail($config, 'masterclub', implode("\n", $out) . "\nexit code $rc", isset($o['dry-run']));
    }
    exit($rc);
}
$base = rtrim(need($o, 'base'), '/');
$host = need($o, 'host');
$token = need($o, 'token');
$port = isset($o['port']) ? (int)$o['port'] : 443;
$dry = isset($o['dry-run']);
$php = PHP_BINARY;
$root = dirname(__DIR__, 2);
chdir($root);

function stamp($msg) { say(date('Y-m-d H:i:s') . " $msg"); }
function run($cmd) {
    exec($cmd . ' 2>&1', $out, $rc);
    foreach ($out as $l) say("    $l");
    return array($rc, $out);
}
function snapshot($m) {
    $s = array();
    $r = q($m, "SELECT product_id, quantity, price, status, stock_status_id, upc, date_modified FROM oc_product");
    while ($x = $r->fetch_assoc()) $s[$x['product_id']] = $x;
    return $s;
}
function save_tsv($file, $snap) {
    $f = fopen($file, 'w');
    fwrite($f, "product_id\tquantity\tprice\tstatus\tstock_status_id\tupc\tdate_modified\n");
    foreach ($snap as $x) fwrite($f, implode("\t", $x) . "\n");
    fclose($f);
}

$m = db_connect($config, true);
$db = $m->db_name;
$run = "$base/runs/daily_{$db}_" . date('Ymd_His');
if (!mkdir($run, 0775, true)) fail("cannot create $run");
stamp("start db=$db run=$run" . ($dry ? ' (dry run)' : ''));

stamp('fetch');
list($rc) = run('python3 -I ' . escapeshellarg("$root/scripts/masterclub/mc_fetch.py") . ' --base=' . escapeshellarg($base));
if ($rc !== 0) fail("mc_fetch.py exit $rc");

stamp('build feed');
list($rc, $out) = run(escapeshellarg($php) . ' ' . escapeshellarg("$root/scripts/masterclub/mc_price_floor.php")
    . ' build --config=' . escapeshellarg($config) . ' --base=' . escapeshellarg($base) . ' --write-feed');
if ($rc !== 0) fail("mc_price_floor.php exit $rc");
$feed_file = null; $rows = -1;
foreach ($out as $l) if (preg_match('/^feed written: (\S+) \((\d+) rows\)/', $l, $mm)) { $feed_file = $mm[1]; $rows = (int)$mm[2]; }
if ($feed_file === null) fail('feed line not found in mc_price_floor.php output');
copy($feed_file, "$run/feed.csv");
if ($rows === 0) { stamp('nothing to raise, done'); exit(0); }
if ($dry) { stamp("dry run: $rows rows would go to DMPRO"); exit(0); }

// feed: sku(code);price usd -> product ids via upc
$want = array();
foreach (file($feed_file, FILE_IGNORE_NEW_LINES) as $i => $l) {
    if ($i === 0) continue;
    $p = explode(';', $l);
    if (count($p) !== 2) continue;
    $ids = rows($m, "SELECT product_id FROM oc_product WHERE upc=" . e($m, 'MC' . $p[0]));
    if (count($ids) !== 1) fail("feed code {$p[0]}: " . count($ids) . ' cards');
    $want[$ids[0]['product_id']] = (float)$p[1];
}
if (count($want) !== $rows) fail('feed rows ' . count($want) . " != $rows");

$before = snapshot($m);
save_tsv("$run/oc_product_before.tsv", $before);
stamp("DMPRO: $rows rows");
$url = "https://127.0.0.1:$port/index.php?route=extension/feed/odmpro_update_csv_link&token=" . rawurlencode($token);
$ch = curl_init($url);
curl_setopt_array($ch, array(CURLOPT_RETURNTRANSFER => 1, CURLOPT_TIMEOUT => 600, CURLOPT_SSL_VERIFYPEER => false, CURLOPT_SSL_VERIFYHOST => 0,
    CURLOPT_HTTPHEADER => array("Host: $host"), CURLOPT_USERAGENT => 'Mozilla/5.0'));
$body = curl_exec($ch);
$code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
curl_close($ch);
say('    http ' . $code . ' ' . mb_substr(trim(strip_tags((string)$body)), 0, 200));
if ($code != 200) fail("DMPRO http $code");

// DMPRO may chain steps: wait until every feed price is in place (max 10 min)
$m2 = db_connect($config, true);
for ($t = 0; $t < 60; $t++) {
    $after = snapshot($m2);
    $missing = 0;
    foreach ($want as $pid => $usd) if (abs((float)$after[$pid]['price'] - $usd) > 0.00005) $missing++;
    if (!$missing) break;
    sleep(10);
    $m2->close(); $m2 = db_connect($config, true);
}
save_tsv("$run/oc_product_after.tsv", $after);
if ($missing) fail("$missing of $rows feed prices not applied after 10 min");

$changed = 0;
foreach ($want as $pid => $usd) if ($after[$pid]['price'] !== $before[$pid]['price']) $changed++;
stamp("done: $changed prices raised");
