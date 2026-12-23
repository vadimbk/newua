<?php
/**
 * new_renumber.php: new product_id and sku for new VIROK cards whose id or sku got taken on the other DB before the deploy (managers add
 * cards by hand on prod). Read only. lsphp74.
 *   new_renumber.php run --work=<W> --prod-config= --dev-config=
 * Every card of <W>/content.json whose product_id or sku is taken on prod by ANOTHER card (not V-<its code>) gets the next id/sku above the
 * maximum of both DBs. Writes content.json (old copy content_before_renumber.json), renumber.json (old -> new), and for ls:
 * renumber_drop.json (journal {old id: created} for gi_enrich.php rollback, deletes the old ls rows) and renumber_ls/content.json (the moved
 * cards only, for gi_enrich.php plan/apply on ls).
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $W = rtrim(need($o, 'work'), '/'); $C = json_decode(file_get_contents("$W/content.json"), true); if (!$C) fail('content.json');
$prod = db_connect(need($o, 'prod-config'), true); $dev = db_connect(need($o, 'dev-config'), true);
$pid = 1 + max((int)rows($prod, "SELECT MAX(product_id) x FROM oc_product")[0]['x'], (int)rows($dev, "SELECT MAX(product_id) x FROM oc_product")[0]['x']);
$skuq = "SELECT MAX(CAST(sku AS UNSIGNED)) x FROM oc_product WHERE sku REGEXP '^[0-9]+$' AND CAST(sku AS UNSIGNED) < 100000";
$sku = 1 + max((int)rows($prod, $skuq)[0]['x'], (int)rows($dev, $skuq)[0]['x']);
$OUT = array(); $MAP = array(); $DROP = array(); $LS = array();
foreach ($C as $p => $c) {
    $upc = $c['create']['upc'];
    $a = rows($prod, "SELECT product_id, upc FROM oc_product WHERE product_id=" . (int)$p . " OR sku=" . e($prod, $c['create']['sku']));
    $taken = false; foreach ($a as $r) if (trim($r['upc']) !== $upc) $taken = true;
    if (!$taken) { $OUT[$p] = $c; continue; }
    $n = $pid++; $c['create']['sku'] = (string)$sku++; $OUT[$n] = $c; $MAP[$p] = array($n, $c['create']['sku'], $c['create']['code']); $DROP[$p] = array('created' => 1); $LS[$n] = $c;
    say("$p -> $n, sku " . $c['create']['sku'] . ", " . $c['create']['code']);
}
if (!$MAP) { say('nothing to renumber'); exit; }
copy("$W/content.json", "$W/content_before_renumber.json") or fail('copy');
file_put_contents("$W/content.json", json_encode($OUT, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
file_put_contents("$W/renumber.json", json_encode($MAP, JSON_PRETTY_PRINT)); file_put_contents("$W/renumber_drop.json", json_encode($DROP));
@mkdir("$W/renumber_ls"); file_put_contents("$W/renumber_ls/content.json", json_encode($LS, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
say(count($MAP) . ' cards renumbered, ' . count($OUT) . ' in content.json');
