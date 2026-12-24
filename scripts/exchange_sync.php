<?php
/**
 * Keeps the Odoo exchange DB up to date after the first load. Run by cron. Read-only on MariaDB.
 * Rules = the answers sent to the integrator on 2026-11-04 (points 15, 16).
 *
 * products: rebuilds the payload of the whole catalogue and compares it with the latest row of
 *   the product, without date_modified. A difference = new row, version + 1, full payload;
 *   existing rows are never changed. A product removed from the site = new row with
 *   deleted = true and the last known payload. New products (version 1) are written by
 *   exchange_writer.php every minute, this script skips them.
 *   Supplier imports set stock to 0 and fill it again some minutes later, so a drop to 0 is
 *   written only after it has lasted ZERO_HOLD seconds; until then the row keeps the last known
 *   quantity and other changes go out as usual. First-seen times are in ZERO_FILE.
 * feeds: supplier_feeds = current snapshot of the supplier feeds. One transaction per supplier:
 *   upsert, codes gone from the feed are deleted, updated_at is set on every row. A feed that
 *   failed to load or has less than half of the previous rows is not applied: the old snapshot
 *   stays, a warning goes to exchange_log. suppliers: only feed_loaded_at, feed_changed_at,
 *   feed_rows change here; priority, vat, active are edited by hand. active = false removes the
 *   rows of that supplier.
 *
 * Config and guards are the same as in exchange_writer.php (/var/www/.exchange/writer.ini):
 * commits only for `site_db`, any other DB runs only with --dry-run.
 *
 * Run: lsphp74 scripts/exchange_sync.php CONFIG products|feeds [--dry-run] [-v]
 * Exit code 0 = ok or the previous run still works; 1 = error (exchange_log and sync.log).
 */

const INI_FILE = '/var/www/.exchange/writer.ini';
const LOG_FILE = '/var/www/.exchange/sync.log';
const ZERO_FILE = '/var/www/.exchange/sync_zero.json';
const ZERO_HOLD = 1800;
const ZERO_MAX_GAP = 1500; // a longer pause between runs restarts the wait: the zero was not watched

ini_set('memory_limit', '512M');
$config = isset($argv[1]) ? $argv[1] : '';
$mode = isset($argv[2]) ? $argv[2] : '';
$dry = in_array('--dry-run', $argv);
if (!is_file($config) || !in_array($mode, array('products', 'feeds'))) {
    fwrite(STDERR, "usage: exchange_sync.php CONFIG products|feeds [--dry-run] [-v]\n");
    exit(1);
}
$lock = fopen("/var/www/.exchange/sync_$mode.lock", 'c');
if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) exit(0);

require $config;
require __DIR__ . '/exchange_lib.php';

function slog($msg) {
    file_put_contents(LOG_FILE, gmdate('Y-m-d H:i:s') . ' UTC ' . DB_DATABASE . ' ' . $msg . "\n", FILE_APPEND);
}

function ex_log($pg, $level, $entity, $msg) {
    $pg->prepare("INSERT INTO exchange_log (side, level, entity, message) VALUES ('site', ?, ?, ?)")
       ->execute(array($level, $entity, mb_substr($msg, 0, 2000)));
}

function run($pg, $sql, $args) {
    $st = $pg->prepare($sql);
    $st->execute($args);
    return $st;
}

// $last: product_id => quantity in the latest exchange row. $since: product_id => time the zero was
// first seen. Puts the last quantity back into rows whose zero is too young; returns the new $since.
function hold_zeroes(&$rows, $last, $since, $now) {
    $next = array();
    foreach ($rows as &$r) {
        $pid = $r['product_id'];
        if ($r['payload']['quantity'] !== 0 || empty($last[$pid]) || $last[$pid] < 0) continue;
        $next[$pid] = isset($since[$pid]) ? (int)$since[$pid] : $now;
        // Cron runs start a few seconds apart, hence the 60 s tolerance.
        if ($now - $next[$pid] < ZERO_HOLD - 60) $r['payload']['quantity'] = $last[$pid];
    }
    unset($r);
    return $next;
}

function sync_products($pg, $dry) {
    $stats = array('checked' => 0, 'changed' => 0, 'deleted' => 0, 'zero_pending' => 0);
    $now = time();
    $state = is_file(ZERO_FILE) ? json_decode(file_get_contents(ZERO_FILE), true) : null;
    $since = $state && $now - $state['at'] <= ZERO_MAX_GAP ? $state['since'] : array();
    $zero = array();
    $site = array_map('intval', array_column(q("SELECT product_id FROM oc_product ORDER BY product_id"), 'product_id'));
    if (!$site) throw new RuntimeException('oc_product is empty');
    foreach (array_chunk($site, CHUNK) as $chunk) {
        list($rows) = ex_build_products($chunk);
        $last = $pg->query("SELECT DISTINCT ON (product_id) product_id, CAST(payload->>'quantity' AS integer) FROM products
                            WHERE source = 'radio-shop' AND product_id IN (" . ids($chunk) . ")
                            ORDER BY product_id, version DESC")->fetchAll(PDO::FETCH_KEY_PAIR);
        $zero += hold_zeroes($rows, $last, $since, $now);
        $json = ex_json($rows);
        if ($json === false) throw new RuntimeException('json_encode: ' . json_last_error_msg());
        $pg->beginTransaction();
        $stats['changed'] += run($pg, "
            INSERT INTO products (product_id, sku, version, status, multi_supplier, unhooked, deleted, updated_at, payload)
            SELECT n.product_id, n.sku, l.version + 1, n.status, n.multi_supplier, n.unhooked, false, n.updated_at, n.payload
            FROM jsonb_to_recordset(CAST(? AS jsonb)) AS n(product_id integer, sku text, status boolean,
                 multi_supplier boolean, unhooked boolean, updated_at timestamp, payload jsonb)
            CROSS JOIN LATERAL (SELECT p.version, p.payload FROM products p
                 WHERE p.source = 'radio-shop' AND p.product_id = n.product_id ORDER BY p.version DESC LIMIT 1) l
            WHERE (l.payload - 'date_modified') IS DISTINCT FROM (n.payload - 'date_modified')
            ON CONFLICT (source, product_id, version) DO NOTHING", array($json))->rowCount();
        if ($dry) $pg->rollBack(); else $pg->commit();
        $stats['checked'] += count($rows);
    }
    $stats['zero_pending'] = count(array_filter($zero, function ($t) use ($now) { return $now - $t < ZERO_HOLD - 60; }));
    if (!$dry) file_put_contents(ZERO_FILE, json_encode(array('at' => $now, 'since' => (object)$zero)));

    $known = $pg->query("SELECT DISTINCT ON (product_id) product_id, deleted FROM products WHERE source = 'radio-shop'
                         ORDER BY product_id, version DESC")->fetchAll(PDO::FETCH_ASSOC);
    $site = array_flip($site);
    $gone = array();
    foreach ($known as $k) if (!$k['deleted'] && !isset($site[(int)$k['product_id']])) $gone[] = (int)$k['product_id'];
    // The list was read before the loop: a product added meanwhile is not a removed one.
    foreach (array_chunk($gone, CHUNK) as $chunk) {
        $alive = array_map('intval', array_column(q("SELECT product_id FROM oc_product WHERE product_id IN (" . ids($chunk) . ")"), 'product_id'));
        $chunk = array_diff($chunk, $alive);
        if (!$chunk) continue;
        $pg->beginTransaction();
        $stats['deleted'] += $pg->exec("
            INSERT INTO products (product_id, sku, version, status, multi_supplier, unhooked, deleted, updated_at, payload)
            SELECT l.product_id, l.sku, l.version + 1, l.status, l.multi_supplier, l.unhooked, true, now() AT TIME ZONE 'UTC',
                   l.payload || '{\"deleted\": true}'::jsonb
            FROM (SELECT DISTINCT ON (product_id) * FROM products WHERE source = 'radio-shop' AND product_id IN (" . ids($chunk) . ")
                  ORDER BY product_id, version DESC) l
            ON CONFLICT (source, product_id, version) DO NOTHING");
        if ($dry) $pg->rollBack(); else $pg->commit();
    }
    if (!$dry && ($stats['changed'] || $stats['deleted'])) ex_log($pg, 'info', 'sync_products', ex_json($stats));
    return $stats;
}

function sync_feeds($pg, $dry) {
    global $SUPPLIERS;
    $stats = array();
    $sup = array();
    foreach ($pg->query("SELECT prefix, active, feed_rows FROM suppliers")->fetchAll(PDO::FETCH_ASSOC) as $r) $sup[$r['prefix']] = $r;
    $new = "jsonb_to_recordset(CAST(? AS jsonb)) AS n(supplier_sku text, price_uah numeric(15,2), purchase_uah numeric(15,2), stock integer, vat boolean)";
    $cols = 'supplier_sku, price_uah, purchase_uah, stock, vat';
    foreach ($SUPPLIERS as $prefix => $s) {
        if (!$s[2] || !isset($sup[$prefix])) continue;
        try {
            $rows = $sup[$prefix]['active'] ? ex_fetch_feed($s[2]) : array();
            $before = (int)run($pg, "SELECT count(*) FROM supplier_feeds WHERE prefix = ?", array($prefix))->fetchColumn();
            if ($sup[$prefix]['active'] && (!$rows || count($rows) * 2 < $before)) {
                throw new RuntimeException("feed {$s[2]} is too short: " . count($rows) . " rows, was $before; the old snapshot is kept");
            }
            $json = ex_json($rows);
            $pg->beginTransaction();
            $changed = (bool)run($pg, "SELECT EXISTS (SELECT $cols FROM $new EXCEPT SELECT $cols FROM supplier_feeds WHERE prefix = ?)
                    OR EXISTS (SELECT $cols FROM supplier_feeds WHERE prefix = ? EXCEPT SELECT $cols FROM $new)",
                array($json, $prefix, $prefix, $json))->fetchColumn();
            run($pg, "INSERT INTO supplier_feeds (prefix, $cols, updated_at) SELECT CAST(? AS text), $cols, now() FROM $new
                      ON CONFLICT (prefix, supplier_sku) DO UPDATE SET price_uah = EXCLUDED.price_uah, purchase_uah = EXCLUDED.purchase_uah,
                          stock = EXCLUDED.stock, vat = EXCLUDED.vat, updated_at = EXCLUDED.updated_at", array($prefix, $json));
            // now() is the transaction start, so rows not touched above are the codes gone from the feed.
            $gone = run($pg, "DELETE FROM supplier_feeds WHERE prefix = ? AND updated_at <> now()", array($prefix))->rowCount();
            run($pg, "UPDATE suppliers SET feed_loaded_at = now(), feed_rows = CAST(? AS integer),
                      feed_changed_at = CASE WHEN CAST(? AS boolean) THEN now() ELSE feed_changed_at END WHERE prefix = ?",
                array(count($rows), $changed ? 't' : 'f', $prefix));
            if ($dry) $pg->rollBack(); else $pg->commit();
            $stats[$prefix] = array('rows' => count($rows), 'was' => $before, 'gone' => $gone, 'changed' => $changed);
        } catch (Exception $e) {
            if ($pg->inTransaction()) $pg->rollBack();
            $stats[$prefix] = array('error' => $e->getMessage());
            slog('WARN ' . $e->getMessage());
            if (!$dry) ex_log($pg, 'warn', 'sync_feeds', $prefix . ': ' . $e->getMessage());
        }
    }
    $changed = array_filter($stats, function ($r) { return !empty($r['changed']); });
    if (!$dry && $changed) ex_log($pg, 'info', 'sync_feeds', ex_json($changed));
    return $stats;
}

$pg = null;
try {
    $ini = parse_ini_file(INI_FILE);
    if (!$ini || empty($ini['site_db'])) throw new RuntimeException('bad ' . INI_FILE);
    if (!$dry && DB_DATABASE !== $ini['site_db']) {
        throw new RuntimeException('site DB ' . DB_DATABASE . ' may run only with --dry-run (site_db = ' . $ini['site_db'] . ')');
    }
    $pg = new PDO("pgsql:host={$ini['host']};port={$ini['port']};dbname={$ini['dbname']}", $ini['user'], $ini['password'],
        array(PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION));
    $pg->exec('SET search_path TO exchange');
    ex_connect();
    $stats = $mode === 'products' ? sync_products($pg, $dry) : sync_feeds($pg, $dry);
    if ($dry || in_array('-v', $argv)) echo ex_json($stats), "\n";
} catch (Exception $e) {
    if ($pg && $pg->inTransaction()) $pg->rollBack();
    slog(($dry ? '[dry-run] ' : '') . "ERROR $mode: " . $e->getMessage());
    if ($pg && !$dry) {
        try { ex_log($pg, 'error', 'sync_' . $mode, $e->getMessage()); } catch (Exception $e2) { slog('ERROR exchange_log: ' . $e2->getMessage()); }
    }
    fwrite(STDERR, $e->getMessage() . "\n");
    exit(1);
}
