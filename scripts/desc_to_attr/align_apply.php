<?php
/**
 * Write RU/UK descriptions accepted by align_check.py (AI Studio alignment, owner 2026-12-21). lsphp74.
 *   apply    --config=<config.php> --accepted=<accepted.json> --save=<dir> [--ids=1,2]
 *   rollback --config=<config.php> --journal=<dir>/align_journal_<ts>.json
 * Each card must still match the snapshot md5 taken by align_dump.php (STOP otherwise); the stored form (plain/escaped) is kept.
 */
require_once __DIR__ . '/desc_to_attr.php';

function al_apply($o) {
    $A = json_decode(file_get_contents(need($o, 'accepted')), true); if (!$A) fail('bad accepted.json');
    if (isset($o['ids'])) $A = array_intersect_key($A, array_flip(explode(',', $o['ids'])));
    $m = db_connect(need($o, 'config'));
    $save = need($o, 'save'); if (!is_dir($save) && !mkdir($save, 0775, true)) fail("cannot create $save");
    $before = array(); $W = array(); $diff = array();
    foreach ($A as $pid => $a) {
        $sn = snap($m, (int)$pid); $before[$pid] = $sn;
        if ($sn['md5'] !== $a['md5']) { $diff[] = $pid; continue; }
        foreach (array(2 => 'ru', 3 => 'uk') as $l => $k) { list($f, $h) = desc_open($sn['desc'][$l]); $W[$pid][$l] = desc_close($f, $a[$k]); }
    }
    if ($diff) fail(count($diff) . ' cards changed since the dump (' . implode(',', $diff) . '): dump and check again');
    $ts = date('Ymd_His');
    file_put_contents("$save/align_before_$ts.json", json_encode($before, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
    q($m, 'START TRANSACTION');
    try {
        foreach ($W as $pid => $d) foreach ($d as $l => $t) q($m, "UPDATE oc_product_description SET description=" . e($m, $t) . " WHERE product_id=" . (int)$pid . " AND language_id=$l");
        foreach ($W as $pid => $d) foreach (rows($m, "SELECT language_id l, description d FROM oc_product_description WHERE product_id=" . (int)$pid . " AND language_id IN (2,3)") as $r)
            if ($r['d'] !== $d[$r['l']]) throw new RuntimeException("card $pid lang $r[l] differs after write");
        q($m, 'COMMIT');
    } catch (Throwable $ex) { $m->query('ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
    $J = array('db' => $m->db_name, 'ts' => $ts, 'after' => array());
    foreach ($W as $pid => $d) $J['after'][$pid] = snap($m, (int)$pid)['md5'];
    file_put_contents("$save/align_journal_$ts.json", json_encode($J));
    say('written ' . count($W) . " cards; journal $save/align_journal_$ts.json");
}

function al_rollback($o) {
    $jf = need($o, 'journal'); $J = json_decode(file_get_contents($jf), true);
    $B = json_decode(file_get_contents(dirname($jf) . "/align_before_$J[ts].json"), true); if (!$J || !$B) fail('journal or backup missing');
    $m = db_connect(need($o, 'config')); if ($m->db_name !== $J['db']) fail('journal is for another DB');
    foreach ($J['after'] as $pid => $md5) if (snap($m, (int)$pid)['md5'] !== $md5) fail("card $pid changed after apply: restore by hand from the backup");
    q($m, 'START TRANSACTION');
    try {
        foreach ($J['after'] as $pid => $md5) foreach ($B[$pid]['desc'] as $l => $d) q($m, "UPDATE oc_product_description SET description=" . e($m, $d) . " WHERE product_id=" . (int)$pid . " AND language_id=" . (int)$l);
        q($m, 'COMMIT');
    } catch (Throwable $ex) { $m->query('ROLLBACK'); fail('rollback aborted: ' . $ex->getMessage()); }
    say('rolled back ' . count($J['after']) . ' cards');
}

$o = opts();
if ($o['_cmd'] === 'apply') al_apply($o);
elseif ($o['_cmd'] === 'rollback') al_rollback($o);
else fail('usage: apply|rollback');
