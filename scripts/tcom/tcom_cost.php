<?php
/**
 * Fill oc_product.cost_price (UAH, goes to SalesDrive as "expenses") of Technocom cards:
 * price list USD x the supplier's own rate, read from the header of tcom-group.com ("1$ = 46"). Vadym 2026-12-20.
 * Only empty cost prices are filled; a value entered earlier is never replaced.
 *
 * Commands (/usr/local/lsws/lsphp74/bin/php):
 *   plan     --config=<cfg> --prices=<tcom.tsv: code, group, name, usd, unit> --ids=<journal of mc_import_new.php apply>
 *   apply    the same + --journal=<json>
 *   rollback --config=<cfg> --journal=<json>
 */
require_once __DIR__ . '/../lib/import_common.php';

function supplier_rate() {
    $ch = curl_init('https://tcom-group.com/');
    curl_setopt_array($ch, array(CURLOPT_RETURNTRANSFER => 1, CURLOPT_FOLLOWLOCATION => 1, CURLOPT_TIMEOUT => 60, CURLOPT_USERAGENT => 'Mozilla/5.0', CURLOPT_ENCODING => ''));
    $h = (string)curl_exec($ch);
    curl_close($ch);
    if (!preg_match('/tcom-curenly"[^>]*>[^<]*1\$\s*=\s*([\d.,]+)/u', $h, $m)) fail('the rate is not on tcom-group.com');
    $r = (float)str_replace(',', '.', $m[1]);
    if ($r < 35 || $r > 80) fail("strange rate $r");
    return $r;
}

$o = opts();
$cmd = $o['_cmd'];
$m = db_connect(need($o, 'config'), $cmd === 'plan');
if ($cmd === 'plan' || $cmd === 'apply') {
    $rate = supplier_rate();
    $P = array();
    foreach (file(need($o, 'prices'), FILE_IGNORE_NEW_LINES) as $l) { $r = explode("\t", $l); $P[mb_strtoupper($r[0])] = (float)$r[3]; }
    $J = json_decode((string)file_get_contents(need($o, 'ids')), true);
    if (empty($J['product_ids'])) fail('no product ids');
    $todo = array(); $filled = 0; $no = array();
    foreach (rows($m, 'SELECT product_id, upc, price, cost_price FROM oc_product WHERE product_id IN (' . implode(',', array_map('intval', $J['product_ids'])) . ')') as $r) {
        if ((float)$r['cost_price'] > 0) { $filled++; continue; }
        $code = preg_match('/^EMT-(\S+)$/u', trim($r['upc']), $a) ? mb_strtoupper($a[1]) : '';
        $usd = isset($P[$code]) ? $P[$code] : 0;
        if (!$usd) { $code = strtr($code, array("\u{0410}" => 'A', "\u{0412}" => 'B', "\u{0421}" => 'C')); $usd = isset($P[$code]) ? $P[$code] : 0; }
        if (!$usd) { $no[] = $r['upc']; continue; }
        $todo[] = array('product_id' => (int)$r['product_id'], 'upc' => $r['upc'], 'usd' => $usd, 'old' => $r['cost_price'], 'new' => sprintf('%.4F', round($usd * $rate, 2)), 'price' => $r['price']);
    }
    say("{$m->db_name}: rate $rate, to fill " . count($todo) . ", already filled $filled, not in the price list " . count($no) . ' ' . implode(' ', $no));
    if ($cmd === 'plan' || !$todo) { foreach (array_slice($todo, 0, 5) as $r) say("  {$r['upc']}: {$r['usd']} USD -> {$r['new']} UAH"); exit; }
    $j = need($o, 'journal');
    if (file_exists($j)) fail("journal $j already exists");
    if (file_put_contents($j, json_encode(array('db' => $m->db_name, 'rate' => $rate, 'time' => date('c'), 'rows' => $todo), JSON_PRETTY_PRINT)) === false) fail('journal');
    q($m, 'START TRANSACTION');
    foreach ($todo as $r) {
        q($m, "UPDATE oc_product SET cost_price={$r['new']} WHERE product_id={$r['product_id']} AND cost_price={$r['old']} AND upc=" . e($m, $r['upc']));
        if ($m->affected_rows !== 1) { q($m, 'ROLLBACK'); fail("changed meanwhile: {$r['upc']}"); }
    }
    q($m, 'COMMIT');
    say('filled ' . count($todo) . ", journal $j");
} elseif ($cmd === 'rollback') {
    $J = json_decode((string)file_get_contents(need($o, 'journal')), true);
    if (!$J || $J['db'] !== $m->db_name) fail('journal of another database');
    $n = 0;
    foreach ($J['rows'] as $r) { q($m, "UPDATE oc_product SET cost_price={$r['old']} WHERE product_id={$r['product_id']} AND cost_price={$r['new']}"); $n += $m->affected_rows; }
    say("restored $n of " . count($J['rows']));
} else fail('command: plan | apply | rollback');
