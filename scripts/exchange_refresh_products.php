<?php
/**
 * Rebuilds products.payload in the Odoo exchange DB from the live site, in place (same version).
 * One-off tool for a payload format change (2026-12-24: `description`, encoded image URLs).
 * Only rows Odoo has not taken yet (processed_at IS NULL) are touched; rows whose payload is
 * already the same are skipped, so the script can be run again. Read-only on MariaDB.
 *
 * It takes the lock of exchange_writer.php, so the cron writer skips its runs meanwhile and
 * catches up by its cursor afterwards. One transaction per 500 products.
 *
 * Run: lsphp74 scripts/exchange_refresh_products.php CONFIG [--dry-run]
 *      CONFIG = OpenCart config.php; commits only for `site_db` of writer.ini.
 */

const INI_FILE  = '/var/www/.exchange/writer.ini';
const LOCK_FILE = '/var/www/.exchange/writer.lock';

ini_set('memory_limit', '512M');
$dry = in_array('--dry-run', $argv);
$config = isset($argv[1]) ? $argv[1] : '';
if (!is_file($config)) {
    fwrite(STDERR, "usage: exchange_refresh_products.php CONFIG [--dry-run]\n");
    exit(1);
}
require $config;
require __DIR__ . '/exchange_lib.php';

$ini = parse_ini_file(INI_FILE);
if (!$dry && DB_DATABASE !== $ini['site_db']) {
    fwrite(STDERR, 'site DB ' . DB_DATABASE . " may run only with --dry-run\n");
    exit(1);
}
$lock = fopen(LOCK_FILE, 'c');
if (!$dry && !flock($lock, LOCK_EX)) exit(1);

$pg = new PDO("pgsql:host={$ini['host']};port={$ini['port']};dbname={$ini['dbname']}", $ini['user'], $ini['password'],
    array(PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION));
$pg->exec('SET search_path TO exchange');
ex_connect();

$b = function ($v) { return $v ? 't' : 'f'; };
$pids = array_map('intval', $pg->query("SELECT product_id FROM products WHERE source = 'radio-shop' AND version = 1
                                        AND processed_at IS NULL ORDER BY product_id")->fetchAll(PDO::FETCH_COLUMN));
$upd = $pg->prepare("UPDATE products SET sku = ?, status = ?, multi_supplier = ?, unhooked = ?, updated_at = ?, payload = ?::jsonb
                     WHERE source = 'radio-shop' AND product_id = ? AND version = 1 AND processed_at IS NULL
                       AND payload IS DISTINCT FROM ?::jsonb");
$stats = array('dry_run' => $dry, 'in_exchange' => count($pids), 'updated' => 0, 'not_on_site' => 0, 'no_description' => 0);
foreach (array_chunk($pids, CHUNK) as $chunk) {
    list($rows, $missing) = ex_build_products($chunk);
    $stats['not_on_site'] += $missing;
    $pg->beginTransaction();
    foreach ($rows as $r) {
        if (!count((array)$r['payload']['description'])) $stats['no_description']++;
        $json = ex_json($r['payload']);
        if ($json === false) throw new RuntimeException('json: product ' . $r['product_id']);
        $upd->execute(array($r['sku'], $b($r['status']), $b($r['multi_supplier']), $b($r['unhooked']), $r['updated_at'],
            $json, $r['product_id'], $json));
        $stats['updated'] += $upd->rowCount();
    }
    if ($dry) $pg->rollBack(); else $pg->commit();
}
if (!$dry) {
    $pg->prepare("INSERT INTO exchange_log (side, level, entity, message) VALUES ('site', 'info', 'refresh_products', ?)")
       ->execute(array(ex_json($stats)));
}
echo ex_json($stats), "\n";
