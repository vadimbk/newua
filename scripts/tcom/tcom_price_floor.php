<?php
/**
 * Raise the prices of our Technocom cards that are below the floor: price list USD x 1.4 (head of sales, 2026-12-20).
 * Prices are only raised, never lowered. Cards with one EMT code only; cards that hold another supplier's code are listed, not changed.
 *
 * Never touched: per-metre wires 7-08xx (the list has the price of a whole reel), lugs 40-0805 / 40-0807 (sold by the piece,
 * listed by the pack), and the wrong code links 28-3863, 40-0018, 13-0475, 50-0352.
 *
 * Commands (/usr/local/lsws/lsphp74/bin/php):
 *   plan     --config=<cfg> --prices=<tcom.tsv: code, group, name, usd, unit> [--out=<tsv>]
 *   apply    --config=<cfg> --prices=<tsv> --journal=<json> [--max=200]   refuses more than --max changes
 *   rollback --config=<cfg> --journal=<json>                              only rows that still hold our value
 */
require_once __DIR__ . '/../lib/import_common.php';
const K = 1.4;
const SKIP = '/^(7-08\d\d\w*|40-0805|40-0807|28-3863|40-0018|13-0475|50-0352)$/iu';

function plan($m, $file) {
    $P = array();
    foreach (file($file, FILE_IGNORE_NEW_LINES) as $l) { $r = explode("\t", $l); if (count($r) >= 5 && (float)$r[3] > 0) $P[mb_strtoupper($r[0])] = $r; }
    if (count($P) < 5000) fail('price list too short: ' . count($P));
    $out = array('raise' => array(), 'skip' => array(), 'composite' => array());
    $special = array_column(rows($m, "SELECT product_id, COUNT(*) n FROM oc_product_special GROUP BY product_id"), 'n', 'product_id');
    foreach (rows($m, "SELECT p.product_id, p.upc, p.price, p.quantity, d.name FROM oc_product p
                       JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=2 WHERE p.upc LIKE '%EMT-%'") as $r) {
        $u = trim($r['upc']);
        $one = preg_match('/^EMT-(\S+)$/u', $u, $a);
        if (!$one && !preg_match('/EMT-([^\s,]+(?:,\d[^\s,]*)?)/u', $u, $a)) continue;
        $code = mb_strtoupper($a[1]);
        if (!isset($P[$code])) continue;
        $usd = (float)$P[$code][3];
        $new = ceil($usd * K * 100 - 1e-6) / 100;
        if ((float)$r['price'] >= $usd * K - 1e-6) continue;
        $kind = !$one ? 'composite' : (preg_match(SKIP, $code) ? 'skip' : 'raise');
        $out[$kind][] = array('product_id' => (int)$r['product_id'], 'upc' => $u, 'usd' => $usd, 'old' => $r['price'], 'new' => sprintf('%.4F', $new),
            'qty' => (int)$r['quantity'], 'special' => isset($special[$r['product_id']]) ? 1 : 0, 'name' => oc_plain($r['name']));
    }
    return $out;
}

$o = opts();
$m = db_connect(need($o, 'config'), $o['_cmd'] === 'plan');
if ($o['_cmd'] === 'plan' || $o['_cmd'] === 'apply') {
    $p = plan($m, need($o, 'prices'));
    say("{$m->db_name}: raise " . count($p['raise']) . ', left as is ' . count($p['skip']) . ', two suppliers ' . count($p['composite'])
        . ', with a special price ' . array_sum(array_column($p['raise'], 'special')));
    if (isset($o['out'])) {
        $t = "kind\t" . "product_id\tupc\tusd\told\tnew\tqty\tspecial\tname\n";
        foreach ($p as $k => $L) foreach ($L as $r) $t .= $k . "\t" . implode("\t", $r) . "\n";
        file_put_contents($o['out'], $t);
    }
    if ($o['_cmd'] === 'plan') exit;
    $j = need($o, 'journal');
    if (file_exists($j)) fail("journal $j already exists");
    if (count($p['raise']) > (isset($o['max']) ? (int)$o['max'] : 200)) fail('too many changes');
    if (!$p['raise']) { say('nothing to do'); exit; }
    q($m, 'START TRANSACTION');
    foreach ($p['raise'] as $r) {
        q($m, 'UPDATE oc_product SET price=' . $r['new'] . ', date_modified=NOW() WHERE product_id=' . $r['product_id'] . ' AND price=' . $r['old'] . ' AND upc=' . e($m, $r['upc']));
        if ($m->affected_rows !== 1) { q($m, 'ROLLBACK'); fail("changed meanwhile: {$r['upc']}"); }
    }
    if (file_put_contents($j, json_encode(array('db' => $m->db_name, 'applied' => date('c'), 'rows' => $p['raise']), JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE)) === false) { q($m, 'ROLLBACK'); fail('journal'); }
    q($m, 'COMMIT');
    say('raised ' . count($p['raise']) . ", journal $j");
} elseif ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true);
    if (!$J || $J['db'] !== $m->db_name) fail('journal of another database');
    $n = 0;
    q($m, 'START TRANSACTION');
    foreach ($J['rows'] as $r) { q($m, 'UPDATE oc_product SET price=' . $r['old'] . ' WHERE product_id=' . (int)$r['product_id'] . ' AND price=' . $r['new']); $n += $m->affected_rows; }
    q($m, 'COMMIT');
    say("restored $n of " . count($J['rows']));
} else fail('command: plan | apply | rollback');
