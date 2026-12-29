<?php
/**
 * Supplier codes on our cards (upc "EMT-<code>"), part of the Tcom import (Vadym 2026-12-22: "fix the importer so that this does not
 * repeat"). Managers type codes by hand in the admin; a wrong code is never updated by the stock run and the goods look missing.
 *
 * Every EMT token of every card is checked against the supplier list (save/tcom/stock/stock.tsv: all codes of cables.kiev.ua, names
 * from research_20261220/site.tsv and tg_listing.tsv). Fixed only on an exact name match (our RU name = a supplier name, spaces,
 * case, punctuation and "ё" ignored), the rest goes to the report:
 *   no dash        "EMT12-1415"  -> "EMT-12-1415"   (the code is a supplier code)
 *   no prefix      "15-0101-6"   -> "EMT-15-0101-6" (a token that is a supplier code and the name matches)
 *   unknown code   "EMT-64123"   -> the supplier code whose name is our name
 *   other goods    "EMT-7-0304A" on a card named like 7-0304 (CU, not CCA) -> the code of our name
 * A leading "1" (unhooked code, see exchange_lib parse_upc) is left alone. A code already on another card is reported, never written.
 * Price guard (2026-12-22, card 7794183: plastic barrel coupler named like the metal coupler 1-0772): a fix to the code of another
 * name ("unknown code", "code of other goods") is written only when supplier retail UAH / our price lies inside the 1st-99th
 * percentile of that ratio over all cards with a plain known code in the same run; outside it goes to the report.
 * In-stock supplier codes without any card are listed for the import of new goods (new_codes.tsv).
 *
 *   plan     --config=<cfg> --out=<dir>          read only: <dir>/codes_plan.tsv, codes_report.tsv, new_codes.tsv
 *   apply    --config=<cfg> --out=<dir>          the plan in one transaction, journal <dir>/codes_journal_<db>_<time>.json
 *   rollback --config=<cfg> --journal=<file>     only where the upc is still the one written
 * lsphp74 (/usr/local/lsws/lsphp74/bin/php).
 */
require __DIR__ . '/../lib/import_common.php';
error_reporting(E_ALL);
mysqli_report(MYSQLI_REPORT_OFF);

$o = opts(); $cmd = $o['_cmd'];
$m = db_connect(need($o, 'config'), $cmd === 'plan');
$base = __DIR__ . '/../../save/tcom';
require_once __DIR__ . '/../lib/upc_lat.php';   // supplier codes with a Cyrillic letter are compared and written in Latin (2026-12-29)

function nkey($s) { return preg_replace('/[^\p{L}\p{N}]+/u', '', mb_strtolower(str_replace(array('ё', 'Ё'), 'е', html_entity_decode(html_entity_decode($s, ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8')))); }

if ($cmd === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('cannot read the journal');
    q($m, 'START TRANSACTION'); $n = 0;
    foreach ($J['rows'] as $r) {
        $now = rows($m, 'SELECT upc FROM oc_product WHERE product_id=' . (int)$r['pid']);
        if (!$now || $now[0]['upc'] !== $r['new']) { say("$r[pid]: changed since the apply, left as it is"); continue; }
        q($m, 'UPDATE oc_product SET upc=' . e($m, $r['old']) . ' WHERE product_id=' . (int)$r['pid']); $n++;
    }
    q($m, 'COMMIT'); say("$n cards rolled back"); exit;
}

// supplier list
$sup = array(); $instock = array();
$f = fopen("$base/stock/stock.tsv", 'r'); fgetcsv($f, 0, "\t");
while (($r = fgetcsv($f, 0, "\t")) !== false) { if (count($r) < 2) continue; $r[0] = look_lat($r[0]); $sup[$r[0]] = ''; if ((int)$r[1] > 0) $instock[$r[0]] = 1; }
fclose($f);
foreach (array(array("$base/research_20261220/site.tsv", 2), array("$base/research_20261220/tg_listing.tsv", 3)) as $src) {
    foreach (file($src[0], FILE_IGNORE_NEW_LINES) as $l) { $c = explode("\t", $l); $c[0] = look_lat($c[0]); if (isset($c[$src[1]]) && isset($sup[$c[0]]) && $sup[$c[0]] === '') $sup[$c[0]] = $c[$src[1]]; }
}
$rozn = array(); foreach (file("$base/research_20261220/site.tsv", FILE_IGNORE_NEW_LINES) as $l) { $c = explode("\t", $l); if (isset($c[6]) && (float)$c[6] > 0) $rozn[look_lat(mb_strtoupper($c[0]))] = (float)$c[6]; }
$byname = array(); foreach ($sup as $code => $name) if ($name !== '') $byname[nkey($name)][] = $code;
$supU = array(); foreach ($sup as $code => $x) $supU[mb_strtoupper($code)] = $code;

// our cards
$cards = rows($m, "SELECT p.product_id pid, p.upc, p.status, p.price, d.name FROM oc_product p JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=2");
$used = array();                                          // supplier code -> pids that carry it as an active token
$tok = function ($upc) { return array_values(array_filter(array_map(function ($t) { return rtrim(trim($t), ','); }, preg_split('/,\s+/', trim($upc))), 'strlen')); };   // "RCS167457, EMT-12-1732A," ends with a comma
foreach ($cards as $c) foreach ($tok($c['upc']) as $t) if (preg_match('/^EMT-(.+)$/i', trim($t), $x) && isset($supU[mb_strtoupper($x[1])])) $used[$supU[mb_strtoupper($x[1])]][] = (int)$c['pid'];

// usual ratio supplier retail UAH / our price over the cards with one plain known code
$ratios = array();
foreach ($cards as $c) if ((float)$c['price'] > 0 && preg_match('/^EMT-([^,\s]+)$/i', trim($c['upc']), $x) && isset($rozn[mb_strtoupper($x[1])])) $ratios[] = $rozn[mb_strtoupper($x[1])] / (float)$c['price'];
sort($ratios); $nr = count($ratios);
$band = $nr >= 100 ? array($ratios[(int)(0.01 * ($nr - 1))], $ratios[(int)(0.99 * ($nr - 1))]) : null;
$price_ok = function ($code, $c) use ($rozn, $band) {
    if ($band === null || (float)$c['price'] <= 0 || !isset($rozn[mb_strtoupper($code)])) return 'no price to compare';
    $r = $rozn[mb_strtoupper($code)] / (float)$c['price'];
    return ($r >= $band[0] && $r <= $band[1]) ? true : sprintf('price does not fit: supplier %.2f UAH / our %.2f = %.1f, usual %.1f-%.1f', $rozn[mb_strtoupper($code)], $c['price'], $r, $band[0], $band[1]);
};
$plan = array(); $report = array();
foreach ($cards as $c) {
    $pid = (int)$c['pid']; $ts = $tok($c['upc']); $new = $ts; $why = array();
    $own = isset($byname[nkey($c['name'])]) ? $byname[nkey($c['name'])] : array();
    foreach ($ts as $i => $t) {
        $t = trim($t);
        if (preg_match('/^1EMT/i', $t)) continue;                                     // unhooked on purpose
        if (preg_match('/^EMT(\d.*)$/i', $t, $x) && isset($supU[mb_strtoupper($x[1])])) { $new[$i] = 'EMT-' . $supU[mb_strtoupper($x[1])]; $why[] = 'no dash'; continue; }
        if (preg_match('/^EMT-(.+)$/i', $t, $x)) {
            $code = isset($supU[mb_strtoupper($x[1])]) ? $supU[mb_strtoupper($x[1])] : null;
            if ($code !== null && ($own === array() || in_array($code, $own, true) || nkey($sup[$code]) === nkey($c['name']))) continue;   // known code, the name does not contradict it
            if (count($own) === 1) {
                $pc = $price_ok($own[0], $c);
                if ($pc !== true) { $report[] = array($pid, $c['status'], $c['upc'], $c['name'], "name equals supplier $own[0], not written: $pc"); continue; }
                $new[$i] = 'EMT-' . $own[0]; $why[] = $code === null ? 'unknown code' : 'code of other goods (' . $code . ')'; continue;
            }
            if ($code === null) $report[] = array($pid, $c['status'], $c['upc'], $c['name'], 'code not at the supplier, no supplier name equals ours' . (count($own) > 1 ? ' (' . implode(' ', $own) . ')' : ''));
            continue;
        }
        if (preg_match('/^\d{1,2}-[0-9A-Za-z]/', $t) && isset($supU[mb_strtoupper($t)]) && in_array($supU[mb_strtoupper($t)], $own, true)) { $new[$i] = 'EMT-' . $supU[mb_strtoupper($t)]; $why[] = 'no prefix'; }
    }
    if (!$why) continue;
    $nu = implode(', ', $new);
    foreach ($new as $t) if (preg_match('/^EMT-(.+)$/', $t, $x) && isset($used[$x[1]]) && array_diff($used[$x[1]], array($pid))) {
        $report[] = array($pid, $c['status'], $c['upc'], $c['name'], "fix to $nu not written: $x[1] is on card " . implode(' ', array_diff($used[$x[1]], array($pid)))); continue 2; }
    $plan[] = array($pid, $c['upc'], $nu, implode('; ', $why), $c['name']);
}
// two cards led to one code in the same run: duplicate cards of one product, his decision, nothing written
$tgt = array(); foreach ($plan as $k => $p) foreach ($tok($p[2]) as $t) if (preg_match('/^EMT-(.+)$/', $t, $x) && !in_array($x[1], array_map(function ($y) { return preg_replace('/^EMT-?/i', '', trim($y)); }, $tok($p[1])), true)) $tgt[$x[1]][] = $k;
foreach ($tgt as $code => $ks) if (count($ks) > 1) { $pids = array(); foreach ($ks as $k) $pids[] = $plan[$k][0];
    foreach ($ks as $k) { $p = $plan[$k]; $report[] = array($p[0], '', $p[1], $p[4], "fix to $code not written: cards " . implode(' ', $pids) . ' lead to the same code (duplicate cards?)'); unset($plan[$k]); } }
$plan = array_values($plan);
$out = need($o, 'out'); if (!is_dir($out)) mkdir($out, 0775, true);

if ($cmd === 'plan') {
    $w = function ($file, $head, $rows) { $f = fopen($file, 'w'); fwrite($f, implode("\t", $head) . "\n"); foreach ($rows as $r) fwrite($f, implode("\t", $r) . "\n"); fclose($f); };
    $w("$out/codes_plan.tsv", array('pid', 'upc now', 'upc new', 'why', 'name'), $plan);
    $w("$out/codes_report.tsv", array('pid', 'status', 'upc', 'name', 'problem'), $report);
    $have = array(); foreach ($cards as $c) foreach ($tok($c['upc']) as $t) if (preg_match('/^1?EMT-?(.+)$/i', trim($t), $x)) $have[mb_strtoupper($x[1])] = 1;
    foreach ($plan as $p) foreach ($tok($p[2]) as $t) if (preg_match('/^EMT-(.+)$/', $t, $x)) $have[mb_strtoupper($x[1])] = 1;
    $nc = array(); foreach ($instock as $code => $x) if (!isset($have[mb_strtoupper($code)])) $nc[] = array($code, $sup[$code]);
    $w("$out/new_codes.tsv", array('code', 'supplier name'), $nc);
    if ($band) say(sprintf('price ratio band %.1f-%.1f over %d cards', $band[0], $band[1], $nr));
    say($m->db_name . ': ' . count($plan) . ' codes to fix, ' . count($report) . ' to look at, ' . count($nc) . ' in-stock codes without a card');
    foreach ($plan as $p) say("  $p[0]: $p[1] -> $p[2] ($p[3])");
    exit;
}
if ($cmd === 'apply') {
    q($m, 'START TRANSACTION'); $J = array('db' => $m->db_name, 'rows' => array());
    foreach ($plan as $p) {
        q($m, 'UPDATE oc_product SET upc=' . e($m, $p[2]) . ' WHERE product_id=' . (int)$p[0] . ' AND upc=' . e($m, $p[1]));
        if ($m->affected_rows !== 1) { q($m, 'ROLLBACK'); fail("$p[0]: upc changed meanwhile, nothing written"); }
        $J['rows'][] = array('pid' => (int)$p[0], 'old' => $p[1], 'new' => $p[2], 'why' => $p[3]);
    }
    $jf = "$out/codes_journal_" . $m->db_name . '_' . date('Ymd_His') . '.json';
    if (file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) { q($m, 'ROLLBACK'); fail('cannot write the journal'); }
    q($m, 'COMMIT'); say(count($J['rows']) . " codes fixed, journal $jf"); exit;
}
fail('command: plan | apply | rollback');
