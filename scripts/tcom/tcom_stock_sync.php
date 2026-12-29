<?php
/**
 * Technocom (upc EMT-<code>) stock: writes <base>/stock/stock.tsv (see tcom_stock_fetch.py) into oc_product.quantity.
 *
 * Writes directly, not through DMPRO: the profile EMT-8012026 zeroes every EMT card first. Only quantity, status and
 * date_modified change, only on cards whose whole upc is one EMT code. A quantity of 100 set by hand is replaced too
 * (Vadym 2026-12-20: "if it is EMT, take it from the site and remove 100").
 * A disabled card is enabled when the supplier has the goods again and the card has a main photo (Vadym 2026-12-23:
 * cards switched off at a zero stock stayed off after the stock came back). Cards are never disabled here. Left alone and counted:
 *   composite  the upc holds another supplier's code as well
 *   unknown    the code is not on cables.kiev.ua or its stock could not be read
 *
 * Commands (/usr/local/lsws/lsphp74/bin/php):
 *   codes    --config=<cfg> --out=<file>                      EMT codes of our cards, for tcom_stock_fetch.py --codes
 *   plan     --config=<cfg> --base=save/tcom                  report only, no DB writes
 *   apply    --config=<cfg> --base=save/tcom                  plan + write, journal.json in the run dir
 *   rollback --config=<cfg> --journal=<journal.json>          restores quantity (and status) where nobody changed it since
 * Options of plan/apply: --low (only codes the supplier shows with 0-2 bars, for the runs between the daily ones),
 *   --hold=<file> (product_ids, one per line: never set to 0, a positive supplier stock is still written).
 */
require __DIR__ . '/../lib/import_common.php';
require_once __DIR__ . '/../lib/upc_lat.php';


error_reporting(E_ALL);
mysqli_report(MYSQLI_REPORT_OFF);
$o = opts();

/** Cards with an EMT code, each with its code (null for a composite upc). */
function emt_cards($m) {
    $out = array();
    foreach (rows($m, "SELECT product_id, sku, upc, quantity, status, image FROM oc_product WHERE upc LIKE '%EMT%'") as $r) {
        $u = mb_strtoupper(trim($r['upc']));
        $r['code'] = preg_match('/^EMT-(\d{1,3}-[^,;\s]+)$/u', $u, $x) ? $x[1] : null;
        $out[(int)$r['product_id']] = $r;
    }
    return $out;
}

function read_stock($base) {
    $meta = json_decode((string)@file_get_contents("$base/stock/stock_meta.json"), true);
    if (!$meta) fail("$base/stock/stock_meta.json missing, run tcom_stock_fetch.py first");
    $age = (time() - $meta['fetched']) / 3600;
    $s = array(); $in = 0;
    foreach (file("$base/stock/stock.tsv", FILE_IGNORE_NEW_LINES) as $i => $l) {
        $p = explode("\t", $l);
        if ($i === 0) { if ($p !== array('code', 'bars', 'pack', 'qty', 'source')) fail('unexpected stock.tsv header'); continue; }
        if (count($p) !== 5 || ($p[3] !== '' && !ctype_digit($p[3]))) fail('bad stock.tsv line ' . ($i + 1));
        $s[$p[0]] = array('bars' => $p[1], 'qty' => $p[3] === '' ? null : (int)$p[3], 'source' => $p[4]);
        if ((int)$p[3] > 0) $in++;
    }
    if (!$in) fail('stock.tsv has nothing in stock, it was not read properly');
    say(sprintf('stock.tsv: %d codes, %d in stock, %.1f h old', count($s), $in, $age));
    // our upc codes are Latin only (2026-12-29), the supplier types some codes with a Cyrillic letter ("5-0115А"): found by the Latin form too
    foreach ($s as $c => $v) { $l = look_lat((string)$c); if (!isset($s[$l])) $s[$l] = $v; }
    return $s;
}

function make_plan($m, $stock, $low, $hold = array()) {
    $cards = emt_cards($m);
    $n = array('composite' => 0, 'unknown' => 0, 'same' => 0, 'not_low' => 0, 'hold' => 0);
    $todo = array(); $report = array();
    foreach ($cards as $id => $c) {
        $old = (int)$c['quantity']; $s = null; $new = null;
        if ($c['code'] === null) $why = 'composite';
        elseif (!isset($stock[$c['code']]) || $stock[$c['code']]['qty'] === null) $why = 'unknown';
        else {
            $s = $stock[$c['code']]; $new = $s['qty'];
            if ($low && (int)$s['bars'] > 2) $why = 'not_low';
            elseif ($old === $new) $why = 'same';
            elseif ($new === 0 && isset($hold[$id])) $why = 'hold';
            else $why = 'write';
        }
        // enable: the supplier has the goods, the card is off and has a main photo (a card without a photo stays off)
        $en = ($why === 'write' || $why === 'same') && (int)$c['status'] === 0 && $new > 0 && trim((string)$c['image']) !== '';
        if ($why === 'write' || $en) $todo[$id] = array('upc' => $c['upc'], 'old' => $old, 'new' => $new) + ($en ? array('status_old' => 0, 'status_new' => 1) : array());
        else $n[$why]++;
        $report[] = array($why . ($en ? '+enable' : ''), $id, $c['sku'], trim($c['upc']), $c['status'], $old, $new, $s ? $s['bars'] : '', $s ? $s['source'] : '');
    }
    $z = $b = $c2 = $e = 0;
    foreach ($todo as $t) {
        if (isset($t['status_new'])) $e++;
        if ($t['old'] === $t['new']) continue;
        if ($t['old'] > 0 && $t['new'] === 0) $z++; elseif ($t['old'] <= 0 && $t['new'] > 0) $b++; else $c2++;
    }
    say('EMT cards: ' . count($cards) . '; to write: ' . count($todo) . " (in stock -> 0: $z, 0 -> in stock: $b, only the number: $c2; enabled: $e)");
    say('left alone: ' . implode(', ', array_map(function ($k) use ($n) { return "$k {$n[$k]}"; }, array_keys($n))));
    return array($todo, $z, $report);
}

function save_report($file, $report) {
    $f = fopen($file, 'w');
    fwrite($f, "action\tproduct_id\tsku\tupc\tstatus\tqty_before\tqty_supplier\tbars\tsource\n");
    foreach ($report as $r) fwrite($f, implode("\t", $r) . "\n");
    fclose($f);
}

/** Set quantities (and status where the item carries status_old/status_new) in one transaction; $from/$to name the
 * journal fields ('old'/'new'). Returns ids skipped because the card changed. */
function write_qty($m, $items, $from, $to) {
    $skipped = array();
    q($m, 'START TRANSACTION');
    try {
        foreach ($items as $id => $t) {
            $st = isset($t['status_' . $from], $t['status_' . $to]) ? array((int)$t['status_' . $from], (int)$t['status_' . $to]) : null;
            q($m, 'UPDATE oc_product SET quantity=' . (int)$t[$to] . ($st ? ', status=' . $st[1] : '') . ', date_modified=NOW() WHERE product_id=' . (int)$id
                . ' AND quantity=' . (int)$t[$from] . ' AND upc=' . e($m, $t['upc']) . ($st ? ' AND status=' . $st[0] : ''));
            if ($m->affected_rows !== 1) $skipped[] = $id;
        }
        q($m, 'COMMIT');
    } catch (Throwable $ex) {
        $m->query('ROLLBACK');
        throw $ex;
    }
    return $skipped;
}

/** Read back every written card. */
function verify_qty($m, $items, $to, $skipped) {
    $bad = array();
    foreach (array_chunk(array_keys($items), 500) as $ids)
        foreach (rows($m, 'SELECT product_id, quantity, status FROM oc_product WHERE product_id IN (' . implode(',', $ids) . ')') as $r) {
            $t = $items[$r['product_id']];
            $differs = (int)$r['quantity'] !== (int)$t[$to] || (isset($t['status_' . $to]) && (int)$r['status'] !== (int)$t['status_' . $to]);
            if ($differs && !in_array((int)$r['product_id'], $skipped, true)) $bad[] = $r['product_id'];
        }
    if ($bad) fail(count($bad) . ' cards differ after the write: ' . implode(',', array_slice($bad, 0, 20)));
}

$cmd = $o['_cmd'];
if ($cmd === 'codes') {
    $m = db_connect(need($o, 'config'), true);
    $codes = array_unique(array_filter(array_column(emt_cards($m), 'code')));
    if (file_put_contents(need($o, 'out'), implode("\n", $codes) . "\n") === false) fail('cannot write ' . $o['out']);
    say(count($codes) . ' codes');
} elseif ($cmd === 'plan' || $cmd === 'apply') {
    $base = rtrim(need($o, 'base'), '/');
    $m = db_connect(need($o, 'config'), $cmd === 'plan');
    $stock = read_stock($base);
    $hold = array();
    if (isset($o['hold'])) {
        $l = is_file((string)$o['hold']) ? file($o['hold'], FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) : array();
        if (!$l || preg_grep('/^\d+$/', $l, PREG_GREP_INVERT)) fail('--hold: file missing, empty or not a list of ids');
        $hold = array_flip(array_map('intval', $l));
    }
    list($todo, $zero, $report) = make_plan($m, $stock, isset($o['low']), $hold);
    $run = "$base/runs/stock_{$cmd}_{$m->db_name}_" . date('Ymd_His') . '_' . getmypid();
    if (!mkdir($run, 0775, true)) fail("cannot create $run");
    save_report("$run/report.tsv", $report);
    say("report: $run/report.tsv");
    if ($cmd === 'plan' || !$todo) { say('nothing written'); exit(0); }
    $journal = array('db' => $m->db_name, 'time' => date('c'), 'items' => $todo);
    if (file_put_contents("$run/journal.json", json_encode($journal, JSON_UNESCAPED_UNICODE)) === false) fail('cannot write the journal');
    $skipped = write_qty($m, $todo, 'old', 'new');
    verify_qty($m, $todo, 'new', $skipped);
    say('written and read back: ' . (count($todo) - count($skipped)) . ', changed by someone else meanwhile: ' . count($skipped));
    say("journal: $run/journal.json");
} elseif ($cmd === 'rollback') {
    $m = db_connect(need($o, 'config'));
    $j = json_decode((string)file_get_contents(need($o, 'journal')), true);
    if (!$j || $j['db'] !== $m->db_name) fail('journal missing or made for another DB');
    $skipped = write_qty($m, $j['items'], 'new', 'old');
    verify_qty($m, $j['items'], 'old', $skipped);
    say('restored: ' . (count($j['items']) - count($skipped)) . ', left as is (changed since): ' . count($skipped));
} else fail('usage: codes | plan | apply | rollback, see the header');
