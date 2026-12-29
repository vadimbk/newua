<?php
/**
 * Writes the approved list "old upc -> new upc" (director 2026-12-29) into oc_product.upc. lsphp74.
 * List: tsv exported from the Google sheet, header sku, name, old, new, what, how, note. Only rows with how = "автоматично" are written,
 * unless --all is given (then every row with a new code).
 *   plan     --config=<cfg> --list=<tsv> [--all]                    read only
 *   apply    --config=<cfg> --list=<tsv> --journal=<new.json> [--all]
 *   rollback --config=<cfg> --journal=<json>                        only where the upc is still the one written
 *   widen    --config=<cfg>                                     upc varchar(32) -> varchar(63), DDL, run once before apply
 * --allow-dup: a new code that is already on another card is written too (reviewed by Anna 2026-12-29), each one is printed.
 * A card is found by sku and old upc; anything else is reported and left alone. SalesDrive is not touched here:
 * on prod send the codes with salesdrive_push.php --barcode-only afterwards.
 */
require_once __DIR__ . '/../lib/import_common.php';
mb_internal_encoding('UTF-8');
const UPC_LEN = 63;   // 63 * 4 bytes < 256: varchar(32) -> varchar(63) needs no table rebuild
$o = opts(); $cmd = $o['_cmd'];
if (!in_array($cmd, array('plan', 'apply', 'rollback', 'widen'), true)) fail('usage: widen | plan | apply | rollback, see the header');
$m = db_connect(need($o, 'config'), $cmd === 'plan');

$col = rows($m, "SHOW FULL COLUMNS FROM oc_product LIKE 'upc'")[0];
preg_match('/^varchar\((\d+)\)$/', $col['Type'], $x); $len = isset($x[1]) ? (int)$x[1] : 0;
if ($cmd === 'widen') {
    if ($len >= UPC_LEN) { say("already $col[Type]"); exit; }
    q($m, 'ALTER TABLE oc_product MODIFY upc varchar(' . UPC_LEN . ") COLLATE $col[Collation] NOT NULL" . ($col['Default'] === null ? '' : ' DEFAULT ' . e($m, $col['Default'])) . ', ALGORITHM=INPLACE, LOCK=NONE');
    say('upc: ' . $col['Type'] . ' -> ' . rows($m, "SHOW COLUMNS FROM oc_product LIKE 'upc'")[0]['Type']); exit;
}
if ($cmd === 'rollback') {
    $J = json_decode((string)file_get_contents(need($o, 'journal')), true); if (!$J) fail('cannot read the journal');
    q($m, 'START TRANSACTION'); $n = $skip = 0;
    foreach ($J as $r) {
        $c = rows($m, 'SELECT upc FROM oc_product WHERE product_id=' . (int)$r['pid'] . ' FOR UPDATE');
        if (!$c || $c[0]['upc'] !== $r['new']) { say("$r[pid]: changed since the apply, left as it is"); $skip++; continue; }
        q($m, 'UPDATE oc_product SET upc=' . e($m, $r['old']) . ' WHERE product_id=' . (int)$r['pid']); $n++;
    }
    q($m, 'COMMIT'); say("rolled back: $n, left: $skip"); exit;
}

$codes = function ($u) { return array_values(array_filter(array_map('trim', explode(',', $u)), 'strlen')); };
$bare = function ($c) { return (bool)preg_match('/^1?[A-Z]+-?$/', $c) || $c === '1A'; };       // a supplier mark without an article
if ($cmd === 'apply') { $jf = need($o, 'journal'); if (file_exists($jf)) fail("$jf exists"); q($m, 'START TRANSACTION'); }
$bySku = array(); $own = array();
foreach (rows($m, 'SELECT product_id, sku, upc FROM oc_product' . ($cmd === 'apply' ? ' FOR UPDATE' : '')) as $r) {
    $bySku[$r['sku']][] = $r;
    foreach ($codes($r['upc']) as $c) $own[mb_strtoupper($c)][(int)$r['product_id']] = 1;
}
$todo = array(); $n = array('manual' => 0, 'already' => 0, 'missing' => 0, 'differs' => 0, 'conflict' => 0);
$f = fopen(need($o, 'list'), 'r'); fgetcsv($f, 0, "\t");
while (($r = fgetcsv($f, 0, "\t")) !== false) {
    list($sku, , $old, $new, , $how) = array_pad($r, 7, ''); $new = trim($new);
    if ($new === '' || ($how !== 'автоматично' && !isset($o['all']))) { $n['manual']++; continue; }
    if ($cmd === 'apply' && mb_strlen($new) > $len) fail("$sku: longer than the column ($len), run widen first");
    if (mb_strlen($new) > UPC_LEN) fail("$sku: longer than " . UPC_LEN . ": $new");
    if (preg_match('/\p{Cyrillic}/u', $new)) fail("$sku: Cyrillic letters in the new code $new");
    $hit = array(); $state = 'missing';
    foreach (isset($bySku[$sku]) ? $bySku[$sku] : array() as $c) {
        if (trim($c['upc']) === trim($old)) $hit[] = $c; elseif (trim($c['upc']) === $new) $state = 'already'; elseif ($state === 'missing') $state = 'differs';
    }
    if (count($hit) !== 1) { $n[$state]++; if ($state !== 'already') say("$state: sku $sku, list '" . trim($old) . "', db '" . (isset($bySku[$sku]) ? $bySku[$sku][0]['upc'] : '') . "'"); continue; }
    $pid = (int)$hit[0]['product_id']; $had = array_map('mb_strtoupper', $codes($hit[0]['upc'])); $bad = '';
    foreach ($codes($new) as $c) {
        $u = mb_strtoupper($c); if (in_array($u, $had, true) || $bare($c)) continue;
        if (isset($own[$u]) && array_diff(array_keys($own[$u]), array($pid))) $bad = "$c is on product " . implode('/', array_diff(array_keys($own[$u]), array($pid)));
        $own[$u][$pid] = 1;
    }
    if ($bad !== '') { $n['conflict']++; say("conflict: sku $sku, $bad"); if (!isset($o['allow-dup'])) continue; }
    $todo[$pid] = array('pid' => $pid, 'sku' => $sku, 'old' => $hit[0]['upc'], 'new' => $new);
}
say('to write: ' . count($todo) . '; not written: ' . implode(', ', array_map(function ($k) use ($n) { return "$k $n[$k]"; }, array_keys($n))));
if ($cmd === 'plan') exit;
if (file_put_contents($jf, json_encode(array_values($todo), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) fail("cannot write $jf");
foreach ($todo as $pid => $t) { q($m, 'UPDATE oc_product SET upc=' . e($m, $t['new']) . " WHERE product_id=$pid"); if ($m->affected_rows !== 1) throw new RuntimeException("$pid: not updated"); }
q($m, 'COMMIT');
$w = 0; foreach (rows($m, 'SELECT product_id, upc FROM oc_product WHERE product_id IN (' . (implode(',', array_keys($todo)) ?: '0') . ')') as $r) if ($r['upc'] === $todo[(int)$r['product_id']]['new']) $w++;
say("written and read back: $w of " . count($todo));
