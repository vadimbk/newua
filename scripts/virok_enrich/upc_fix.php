<?php
/**
 * Virok cards whose upc is spelt otherwise than the code of the supplier feed (a space, "_" for "-"): the DMPRO import V- finds no
 * card and skips its price and stock. Sets the upc to V-<feed code>. lsphp74.
 *   upc_fix.php fix      --config=<config.php> --tsv=upc_fix.tsv --feed=<Virok YML> --journal=<file.json> [--dry-run]
 *   upc_fix.php rollback --config=<config.php> --journal=<file.json>
 * TSV: product_id, old upc (exact bytes), new upc. Checks: the stored upc is the old one, the new upc is on no other card,
 * the code after "V-" is a vendorCode of the feed. One transaction.
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J as $r) q($m, 'UPDATE oc_product SET upc=' . e($m, $r['upc']) . ' WHERE product_id=' . (int)$r['product_id']);
    q($m, 'COMMIT'); say(count($J) . ' upc rolled back'); exit;
}
if ($o['_cmd'] !== 'fix') fail('fix | rollback');
$FEED = array(); $r = new XMLReader(); if (!$r->open(need($o, 'feed'), null, LIBXML_NONET | LIBXML_PARSEHUGE)) fail('cannot open the feed');
while ($r->read()) if ($r->nodeType == XMLReader::ELEMENT && $r->name == 'vendorCode') $FEED[$r->readString()] = true;
if (count($FEED) < 1000) fail('feed has only ' . count($FEED) . ' codes');
q($m, 'START TRANSACTION'); $J = array();
try {
    foreach (file(need($o, 'tsv'), FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) {
        if ($l[0] === '#') continue; $x = explode("\t", $l); if (count($x) !== 3) throw new RuntimeException("bad line: $l");
        list($pid, $old, $new) = array((int)$x[0], $x[1], $x[2]);
        $p = rows($m, "SELECT upc, BINARY upc = BINARY " . e($m, $old) . " same FROM oc_product WHERE product_id=$pid");
        if (!$p) throw new RuntimeException("$pid: no card");
        if (!$p[0]['same']) throw new RuntimeException("$pid: upc is [" . $p[0]['upc'] . "], not [$old]");
        if (!isset($FEED[substr($new, 2)]) || substr($new, 0, 2) !== 'V-') throw new RuntimeException("$pid: [$new] is not V-<feed code>");
        $d = rows($m, "SELECT product_id FROM oc_product WHERE TRIM(upc)=" . e($m, $new) . " AND product_id<>$pid");
        if ($d) throw new RuntimeException("$pid: $new is already on card " . $d[0]['product_id']);
        $J[] = array('product_id' => $pid, 'upc' => $p[0]['upc'], 'new' => $new);
        q($m, 'UPDATE oc_product SET upc=' . e($m, $new) . " WHERE product_id=$pid");
        say("$pid\t[" . $p[0]['upc'] . "] -> [$new]");
    }
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run: ' . count($J) . ' upc, nothing written'); exit; }
    file_put_contents(need($o, 'journal'), json_encode($J, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) or fail('journal');
    q($m, 'COMMIT'); say(count($J) . ' upc fixed, journal ' . $o['journal']);
} catch (Exception $ex) { q($m, 'ROLLBACK'); fail($ex->getMessage()); }
