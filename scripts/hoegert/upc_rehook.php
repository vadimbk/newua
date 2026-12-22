<?php
/**
 * HOEGERT cards of an EAN the eopt feed gives to several articles get upc BOC-<EAN>-<article> (upc_rehook.tsv), the stable row
 * the parser on CT 124 writes for every offer since 2026-12-22 (the "<EAN>-1" row moves between articles). lsphp74.
 *   upc_rehook.php fix      --config=<config.php> --tsv=<rules> --feed=<eopt feed xml> --journal=<file.json> [--dry-run]
 *   upc_rehook.php rollback --config=<config.php> --journal=<file.json>
 * TSV: product_id, old upc, new upc. Checks: the stored upc is the old one (spaces ignored), the new upc is on no other card,
 * the article at the end of the new upc is the article of the card name, and the feed gives that EAN to this article and to at least
 * one other (a shared EAN). One transaction.
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J as $r) q($m, 'UPDATE oc_product SET upc=' . e($m, $r['upc']) . ' WHERE product_id=' . (int)$r['product_id']);
    q($m, 'COMMIT'); say(count($J) . ' upc rolled back'); exit;
}
if ($o['_cmd'] !== 'fix') fail('fix | rollback');
$FEED = array();
if ($o['_cmd'] === 'fix') { $x = simplexml_load_file(need($o, 'feed'), null, LIBXML_NONET | LIBXML_PARSEHUGE); if (!$x) fail('cannot parse the feed');
    foreach ($x->shop->offers->offer as $of) $FEED[trim((string)$of->sku)][strtoupper(trim((string)$of->code))] = true; }
$art = function ($s) { return preg_match('/\(+([^()]+)\)\s*$/u', trim(oc_plain(oc_plain($s))), $x) ? strtoupper(trim($x[1])) : ''; };
q($m, 'START TRANSACTION'); $J = array();
try {
    foreach (file(need($o, 'tsv'), FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) {
        if ($l[0] === '#') continue; $x = explode("\t", $l); if (count($x) !== 3) throw new RuntimeException("bad line: $l");
        list($pid, $old, $new) = array((int)$x[0], trim($x[1]), trim($x[2]));
        $p = rows($m, "SELECT upc, (SELECT name FROM oc_product_description d WHERE d.product_id=p.product_id AND d.language_id=3) uk FROM oc_product p WHERE product_id=$pid");
        if (!$p) throw new RuntimeException("$pid: no card");
        if (trim($p[0]['upc']) !== $old) throw new RuntimeException("$pid: upc is " . $p[0]['upc'] . ", not $old");
        $a = $art($p[0]['uk']); if ($a === '' || strpos($new, 'BOC-') !== 0 || substr($new, -strlen($a) - 1) !== '-' . $a)
            throw new RuntimeException("$pid: article of the name '$a' is not the end of $new");
        if (rows($m, 'SELECT 1 FROM oc_product WHERE TRIM(upc)=' . e($m, $new) . " AND product_id<>$pid")) throw new RuntimeException("$pid: $new is on another card");
        $ean = substr($new, 4, -strlen($a) - 1);
        if (!isset($FEED[$ean][$a]) || count($FEED[$ean]) < 2) throw new RuntimeException("$pid: the feed does not give the shared EAN $ean to $a");
        q($m, 'UPDATE oc_product SET upc=' . e($m, $new) . " WHERE product_id=$pid");
        $J[] = array('product_id' => $pid, 'upc' => $p[0]['upc']); say("$pid: {$p[0]['upc']} -> $new");
    }
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run: ' . count($J) . ' cards'); exit; }
    $jf = need($o, 'journal'); if (!file_put_contents($jf, json_encode($J))) throw new RuntimeException('journal not written');
    q($m, 'COMMIT'); say(count($J) . " upc changed, journal $jf");
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
