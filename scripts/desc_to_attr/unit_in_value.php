<?php
/**
 * A unit attribute ("Вес, кг") whose value repeats the unit ("1.9 кг") shows "Вес, кг: 1.9 кг". The value loses the unit
 * when, in BOTH languages, the value is "<number(s)> <unit of the same class as the name>" and the numbers agree
 * (unit classes and parsing: scripts/lib/attr_units.php). Owner 2026-12-21: do it for YATO on ls. lsphp74.
 *
 *   apply    --config=<config.php> --manufacturer=<id> --save=<dir> [--dry]
 *   rollback --config=<config.php> --journal=<dir>/units_journal_<ts>.json
 */
require_once dirname(__DIR__) . '/lib/attr_units.php';
set_error_handler(function ($no, $msg, $file, $line) { throw new ErrorException($msg, 0, $no, $file, $line); });

function uv_rows($m, $man) {
    $R = array();
    foreach (rows($m, "SELECT pa.product_id p, pa.attribute_id a, pa.language_id l, ad.name n, pa.text t FROM oc_product_attribute pa
                       JOIN oc_product pr ON pr.product_id=pa.product_id AND pr.manufacturer_id=" . (int)$man . "
                       JOIN oc_attribute at ON at.attribute_id=pa.attribute_id AND at.attribute_group_id=8
                       JOIN oc_attribute_description ad ON ad.attribute_id=pa.attribute_id AND ad.language_id=pa.language_id
                       WHERE pa.language_id IN (2,3)") as $r) $R[$r['p'] . '/' . $r['a']][(int)$r['l']] = $r;
    return $R;
}

function uv_apply($o) {
    $m = db_connect(need($o, 'config'));
    $save = need($o, 'save'); if (!is_dir($save) && !mkdir($save, 0775, true)) fail("cannot create $save");
    $W = array(); $half = 0;
    foreach (uv_rows($m, need($o, 'manufacturer')) as $k => $L) {
        if (!isset($L[2], $L[3])) continue;
        $new = array();
        foreach (array(2, 3) as $l) {
            $cl = name_unit($L[$l]['n'], $l)[1]; if ($cl === '') continue 2;
            $v = value_unit($L[$l]['t'], $l);
            if ($v === null || $v[1] !== $cl) { $new = null; break; }
            $new[$l] = $v[0];
        }
        if ($new === null) { if (value_unit($L[2]['t'], 2) !== null && value_unit($L[2]['t'], 2)[1] !== '' || value_unit($L[3]['t'], 3) !== null && value_unit($L[3]['t'], 3)[1] !== '') $half++; continue; }
        if (num_sig($new[2]) !== num_sig($new[3]) || $new[2] === '') { $half++; continue; }
        $W[$k] = array('p' => (int)$L[2]['p'], 'a' => (int)$L[2]['a'], 'old' => array(2 => $L[2]['t'], 3 => $L[3]['t']), 'new' => $new);
    }
    $cards = count(array_unique(array_map(function ($w) { return $w['p']; }, $W)));
    say(count($W) . " attribute pairs on $cards cards lose the unit; $half pairs left (unit only in one language or numbers differ)");
    $i = 0; foreach ($W as $w) { if ($i++ >= 12) break; say('  ' . oc_plain($w['old'][2]) . ' -> ' . $w['new'][2] . ' | ' . oc_plain($w['old'][3]) . ' -> ' . $w['new'][3]); }
    if (isset($o['dry'])) return;
    $ts = date('Ymd_His');
    q($m, 'START TRANSACTION');
    try {
        foreach ($W as $w) foreach (array(2, 3) as $l) {
            q($m, "UPDATE oc_product_attribute SET text=" . e($m, oc($w['new'][$l])) . " WHERE product_id=$w[p] AND attribute_id=$w[a] AND language_id=$l AND text=" . e($m, $w['old'][$l]));
            if ($m->affected_rows !== 1) throw new RuntimeException("card $w[p] attribute $w[a] lang $l changed meanwhile ($m->affected_rows rows)");
        }
        q($m, 'COMMIT');
    } catch (Throwable $ex) { $m->query('ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
    file_put_contents("$save/units_journal_$ts.json", json_encode(array('db' => $m->db_name, 'rows' => array_values($W)), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
    $bad = 0; foreach ($W as $w) foreach (array(2, 3) as $l) if (rows($m, "SELECT text FROM oc_product_attribute WHERE product_id=$w[p] AND attribute_id=$w[a] AND language_id=$l")[0]['text'] !== oc($w['new'][$l])) $bad++;
    say("applied; read back: $bad differences; journal $save/units_journal_$ts.json");
}

function uv_rollback($o) {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal');
    $m = db_connect(need($o, 'config')); if ($m->db_name !== $J['db']) fail('journal is for another DB');
    q($m, 'START TRANSACTION');
    try {
        foreach ($J['rows'] as $w) foreach (array(2, 3) as $l) {
            q($m, "UPDATE oc_product_attribute SET text=" . e($m, $w['old'][$l]) . " WHERE product_id=$w[p] AND attribute_id=$w[a] AND language_id=$l AND text=" . e($m, oc($w['new'][$l])));
            if ($m->affected_rows !== 1) throw new RuntimeException("card $w[p] attribute $w[a] lang $l changed after apply");
        }
        q($m, 'COMMIT');
    } catch (Throwable $ex) { $m->query('ROLLBACK'); fail('rollback aborted: ' . $ex->getMessage()); }
    say('rolled back ' . count($J['rows']) . ' pairs');
}

$o = opts();
if ($o['_cmd'] === 'apply') uv_apply($o);
elseif ($o['_cmd'] === 'rollback') uv_rollback($o);
else fail('usage: apply|rollback (see the header)');
