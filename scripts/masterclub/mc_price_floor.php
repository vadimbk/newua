<?php
/**
 * Masterclub (upc MC<code>) price floor: a card whose site price is below purchase x coef gets raised to it.
 * Purchase = column "Ts 2000" of price2000.xls (USD) x the USD rate of mc500.xml, see scripts/masterclub/mc_fetch.py.
 * Decided 2026-12-19: floor = Ts2000 x 1.4, prices only go up, all writes go through DMPRO.
 *
 * This script only reads the DB. It writes a report and, with --write-feed, the DMPRO feed
 * `sku;price` (sku = Masterclub code, price = new site price in USD) that a DMPRO profile with
 * left_prefix MC reads. Only cards that must be raised are in the feed, so DMPRO touches nothing else.
 * Every run also writes snapshot.tsv (all MC cards before) and rollback.csv (old prices of the raised cards,
 * same format: put it in place of the feed and run the profile again to undo).
 *
 * Skipped (reported, never in the feed):
 *   dup_code   the code sits on 2+ cards (DMPRO matches only a single exact upc)
 *   no_p2000   code missing in price2000.xls or no price there
 *   no_price   the card has price 0
 *   too_big    the raise exceeds --max-raise (price list error or a card that needs a look)
 *
 * Usage (lsphp74):
 *   php scripts/masterclub/mc_price_floor.php build --config=html/config.php --base=save/masterclub
 *       [--coef=1.4] [--max-raise=0.5] [--max-age-days=4] [--write-feed]
 */
require __DIR__ . '/../lib/import_common.php';

$o = opts();
if ($o['_cmd'] !== 'build') fail('usage: build --config=... --base=... [--write-feed]');
$base = rtrim(need($o, 'base'), '/');
$coef = isset($o['coef']) ? (float)$o['coef'] : 1.4;
$max_raise = isset($o['max-raise']) ? (float)$o['max-raise'] : 0.5;
$max_age = isset($o['max-age-days']) ? (float)$o['max-age-days'] : 4;
if ($coef < 1.05 || $coef > 3) fail("suspicious --coef=$coef");

// --- price list -----------------------------------------------------------------------------------
$meta = json_decode((string)@file_get_contents("$base/current/meta.json"), true);
if (!$meta) fail("$base/current/meta.json missing, run mc_fetch.py first");
$rate = (float)$meta['usd_rate'];
if ($rate < 30 || $rate > 80) fail("suspicious USD rate $rate in meta.json");
$age = (time() - strtotime($meta['price2000_generated'])) / 86400;
if ($age > $max_age) fail(sprintf('price2000.xls is %.1f days old (generated %s), limit %s', $age, $meta['price2000_generated'], $max_age));

$plist = array();
$fh = fopen("$base/current/prices.tsv", 'r');
$head = fgetcsv($fh, 0, "\t", "\0");
while (($r = fgetcsv($fh, 0, "\t", "\0")) !== false) {
    $r = array_combine($head, $r);
    $plist[$r['code']] = $r;
}
fclose($fh);
if (count($plist) < 10000) fail('prices.tsv has only ' . count($plist) . ' codes');

// --- site ----------------------------------------------------------------------------------------
$m = db_connect(need($o, 'config'), true);
$uah = (float)rows($m, "SELECT value FROM oc_currency WHERE code='UAH'")[0]['value'];
$usd = (float)rows($m, "SELECT value FROM oc_currency WHERE code='USD'")[0]['value'];
if ($usd != 1.0 || $uah < 30 || $uah > 80) fail("unexpected currencies USD=$usd UAH=$uah");

$cards = rows($m, "SELECT p.product_id, TRIM(p.upc) upc, p.price, p.status, p.quantity, p.date_modified, IFNULL(d.name,'') name
                   FROM oc_product p LEFT JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=2
                   WHERE TRIM(p.upc) REGEXP '^MC[0-9]+$'");
$by_code = array();
foreach ($cards as $c) $by_code[substr($c['upc'], 2)][] = $c;

$specials = array();
foreach (rows($m, "SELECT ps.product_id, MIN(ps.price) price FROM oc_product_special ps JOIN oc_product p ON p.product_id=ps.product_id
                   WHERE TRIM(p.upc) REGEXP '^MC[0-9]+$' AND (ps.date_start='0000-00-00' OR ps.date_start<=CURDATE())
                     AND (ps.date_end='0000-00-00' OR ps.date_end>=CURDATE()) GROUP BY ps.product_id") as $s)
    $specials[$s['product_id']] = (float)$s['price'];

// --- decide --------------------------------------------------------------------------------------
$report = array();
$feed = array();
$rollback = array();
$count = array();
foreach ($by_code as $code => $list) {
    foreach ($list as $c) {
        $p2000 = isset($plist[$code]) && $plist[$code]['p2000'] !== '' ? (float)$plist[$code]['p2000'] : 0.0;
        $site_uah = (float)$c['price'] * $uah;
        $purchase_uah = $p2000 * $rate;
        $floor_uah = $p2000 > 0 ? ceil($purchase_uah * $coef - 1e-6) : 0;
        $row = array(
            'product_id' => $c['product_id'], 'code' => $code, 'status' => $c['status'], 'qty' => $c['quantity'],
            'name' => str_replace("\t", ' ', oc_plain($c['name'])),
            'site_uah' => round($site_uah, 2), 'p2000_usd' => $p2000, 'purchase_uah' => round($purchase_uah, 2),
            'floor_uah' => $floor_uah, 'coef_now' => $purchase_uah > 0 ? round($site_uah / $purchase_uah, 3) : '',
            'raise_pct' => '', 'new_usd' => '', 'new_uah' => '',
            'special_uah' => isset($specials[$c['product_id']]) ? round($specials[$c['product_id']] * $uah, 2) : '',
            'action' => '',
        );
        if (count($list) > 1) $row['action'] = 'dup_code';
        elseif ($p2000 <= 0) $row['action'] = 'no_p2000';
        elseif ((float)$c['price'] <= 0) $row['action'] = 'no_price';
        elseif ($site_uah < $floor_uah - 0.005) {
            $raise = $floor_uah / $site_uah - 1;
            // smallest USD value (4 decimals, the column scale) that shows at least floor_uah
            $new_usd = ceil($floor_uah / $uah * 10000 - 1e-6) / 10000;
            $row['raise_pct'] = round($raise * 100, 1);
            $row['new_usd'] = sprintf('%.4f', $new_usd);
            $row['new_uah'] = round($new_usd * $uah, 2);
            if ($raise > $max_raise) $row['action'] = 'too_big';
            else {
                $row['action'] = 'raise';
                $feed[$code] = $row['new_usd'];
                $rollback[$code] = $c['price'];   // exact DB value, restores the old price through the same profile
            }
        } else $row['action'] = 'ok';
        // specials are never changed here, only flagged for a manager
        if ($row['special_uah'] !== '' && $row['special_uah'] < $floor_uah) $row['action'] .= '+special_below_floor';
        $count[$row['action']] = (isset($count[$row['action']]) ? $count[$row['action']] : 0) + 1;
        $report[] = $row;
    }
}

// loss first, then in stock, then the biggest raise
$order = array('too_big' => 0, 'raise' => 1, 'dup_code' => 2, 'no_price' => 3, 'no_p2000' => 4, 'ok' => 5);
usort($report, function ($a, $b) use ($order) {
    $ka = $order[explode('+', $a['action'])[0]];
    $kb = $order[explode('+', $b['action'])[0]];
    if ($ka !== $kb) return $ka - $kb;
    $la = $a['site_uah'] < $a['purchase_uah'];
    $lb = $b['site_uah'] < $b['purchase_uah'];
    if ($la !== $lb) return $lb - $la;
    if (($a['qty'] > 0) !== ($b['qty'] > 0)) return ($b['qty'] > 0) - ($a['qty'] > 0);
    return ($b['raise_pct'] === '' ? 0 : $b['raise_pct']) <=> ($a['raise_pct'] === '' ? 0 : $a['raise_pct']);
});

$run = "$base/runs/floor_" . $m->db_name . '_' . date('Ymd_His');
if (!is_dir($run) && !mkdir($run, 0775, true)) fail("cannot create $run");
$out = fopen("$run/report.tsv", 'w');
fwrite($out, implode("\t", array_keys($report[0])) . "\n");
foreach ($report as $r) fwrite($out, implode("\t", $r) . "\n");
fclose($out);

// snapshot of every MC card before the run, and the feed that puts the raised prices back
$snap = fopen("$run/snapshot.tsv", 'w');
fwrite($snap, "product_id\tupc\tprice\tquantity\tstatus\tdate_modified\n");
foreach ($cards as $c) fwrite($snap, "{$c['product_id']}\t{$c['upc']}\t{$c['price']}\t{$c['quantity']}\t{$c['status']}\t{$c['date_modified']}\n");
fclose($snap);
$back = "sku;price\n";
foreach ($rollback as $code => $price) $back .= "$code;$price\n";
file_put_contents("$run/rollback.csv", $back);

$csv = "sku;price\n";
foreach ($feed as $code => $price) $csv .= "$code;$price\n";
file_put_contents("$run/feed.csv", $csv);
if (isset($o['write-feed'])) {
    $target = "$base/feed/mc_price_floor_" . $m->db_name . '.csv';
    if (file_put_contents("$target.tmp", $csv) === false || !rename("$target.tmp", $target)) fail("cannot write $target");
    say("feed written: $target (" . count($feed) . ' rows)');
}

ksort($count);
say(sprintf('DB %s, UAH %.2f, Masterclub USD rate %.2f, price2000 generated %s, coef %.2f, max raise %d%%',
    $m->db_name, $uah, $rate, $meta['price2000_generated'], $coef, $max_raise * 100));
say('cards ' . count($cards) . ', codes ' . count($by_code));
foreach ($count as $k => $n) say("  $k: $n");
say("report: $run/report.tsv, rollback feed: $run/rollback.csv, snapshot: $run/snapshot.tsv");
