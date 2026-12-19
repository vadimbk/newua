<?php
// units_rest.php <config.php> <backup_dir> [--apply] [--show=N]
// What units_merge.php left under unit-less group-8 attributes, 2026-12-19 (owner: "разбери оставшиеся значения без единицы").
//  1. alias:  attributes with a wrong unit in the name (scripts/attr_pair_alias.tsv, INTERTOOL feed unit field) go to the
//             listed pair; a value ending with a number gets the unit ("цилиндрический 6" -> "цилиндрический 6 мм").
//  2. fold:   every card row of a unit-less attribute that has unit siblings goes through attr_unit_fold() with the card's
//             category (first by RU name), the rule the imports and rebuild_int.php use: ranges with a unit
//             ("от -20 до +50 °С"), plain numbers by scripts/attr_plain_rules.tsv. A card that already has the target:
//             same numbers -> the source row is dropped, other -> both stay.
//  3. empty:  card rows of group 8 whose texts are all empty are removed.
//  4. unused: group-8 attributes without card rows and not used by oc_status stickers are removed with their DAE rows.
// Attribute ids differ between ls and prod: everything is found by names.
require '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_common.php';
require '/var/www/ls.radio-shop.com.ua/scripts/lib/attr_units.php';
require __DIR__ . '/dae_move.php';
$o = array('apply' => false, 'show' => 0);
foreach (array_slice($argv, 3) as $a) { if ($a === '--apply') $o['apply'] = true; elseif (preg_match('/^--show=(\d+)$/', $a, $mm)) $o['show'] = (int)$mm[1]; }
list(, $cfg, $bdir) = $argv;
$bdir = rtrim($bdir, '/');
$m = db_connect($cfg, false);
$st = array('alias_rows_moved' => 0, 'alias_rows_dropped_same' => 0, 'alias_conflicts' => 0, 'alias_attrs_deleted' => 0,
            'fold_rows_moved' => 0, 'fold_rows_dropped_same' => 0, 'fold_conflicts' => 0, 'fold_attrs_deleted' => 0,
            'empty_rows_deleted' => 0, 'unused_attrs_deleted' => 0, 'unused_dae_rows' => 0);
$flow = array(); $conf = array();
$ref = array(); foreach (rows($m, "SELECT attribute_id a, name_attribute_id b FROM oc_status") as $r) { $ref[(int)$r['a']] = true; $ref[(int)$r['b']] = true; }

function attrs($m) {
    $A = array();
    foreach (rows($m, "SELECT a.attribute_id id, r.name ru, u.name uk, (SELECT COUNT(*) FROM oc_product_attribute pa WHERE pa.attribute_id=a.attribute_id) used
        FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
        JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3 WHERE a.attribute_group_id=8") as $r)
        $A[(int)$r['id']] = array('ru' => oc_plain($r['ru']), 'uk' => oc_plain($r['uk']), 'used' => (int)$r['used'], 'key' => attr_pair_key($r['ru'], $r['uk']));
    return $A;
}
/** attribute id per name pair: the most used one */
function pair_ids($A) { $P = array(); uasort($A, function ($x, $y) { return $y['used'] <=> $x['used']; }); foreach ($A as $id => $a) if (!isset($P[$a['key']])) $P[$a['key']] = $id; return $P; }
function card_rows($m, $pid, $aid) { $o = array(); foreach (rows($m, "SELECT language_id, text FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid") as $r) $o[(int)$r['language_id']] = $r['text']; return $o; }
function cat_of($m, $pid) { $r = rows($m, "SELECT MIN(cd.name) n FROM oc_product_to_category pc JOIN oc_category_description cd ON cd.category_id=pc.category_id AND cd.language_id=2 WHERE pc.product_id=$pid"); return oc_plain((string)$r[0]['n']); }
/**
 * Card row of $s moved to $t with new RU/UK texts; returns 'moved' | 'same' | 'conflict'.
 * Same = the card already has $t with the same numbers (or the same text when there are no numbers).
 */
function move_row($m, $pid, $s, $t, $ru, $uk) {
    $have = card_rows($m, $pid, $t);
    if ($have && trim(implode('', array_map('oc_plain', $have))) === '') {  // the card has the target with empty texts
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$t"); $have = array();
    }
    if ($have) {
        $sig = function ($x) { $x = oc_plain($x); $n = num_sig($x); return $n !== '' ? $n : mb_strtolower(trim($x)); };
        if ((!isset($have[2]) || $sig($have[2]) === $sig($ru)) && (!isset($have[3]) || $sig($have[3]) === $sig($uk))) {
            // a one-language target row (old INTERTOOL cards) gets the other language from the source
            foreach (array(2 => $ru, 3 => $uk) as $l => $tx) if (!isset($have[$l]))
                q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ($pid, $t, $l, " . e($m, oc($tx)) . ")");
            q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$s"); return 'same';
        }
        return 'conflict';
    }
    q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES ($pid, $t, 2, " . e($m, oc($ru)) . "), ($pid, $t, 3, " . e($m, oc($uk)) . ")");
    q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$s AND language_id IN (2,3)");
    q($m, "UPDATE oc_product_attribute SET attribute_id=$t WHERE product_id=$pid AND attribute_id=$s");  // other languages, if any
    return 'moved';
}
function checks($m) { return array_map('intval', rows($m, "SELECT
        (SELECT COUNT(*) FROM oc_product_attribute pa WHERE NOT EXISTS (SELECT 1 FROM oc_attribute a WHERE a.attribute_id=pa.attribute_id)) orphan_rows,
        (SELECT COUNT(*) FROM (SELECT product_id, attribute_id FROM oc_product_attribute pa WHERE language_id IN (2,3) GROUP BY product_id, attribute_id HAVING COUNT(DISTINCT language_id)=1) x) split_pairs,
        (SELECT COUNT(*) FROM oc_attribute a WHERE attribute_group_id=8 AND NOT EXISTS (SELECT 1 FROM oc_attribute_description d WHERE d.attribute_id=a.attribute_id AND d.language_id=2 AND d.name<>'')) no_ru_name,
        (SELECT COUNT(*) FROM oc_dae_attribute d WHERE NOT EXISTS (SELECT 1 FROM oc_attribute a WHERE a.attribute_id=d.attribute_id)) dae_orphans")[0]); }
function drop_attr($m, $s, $t) {
    if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE attribute_id=$s LIMIT 1")) return false;
    dae_move($m, $s, $t);
    q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$s"); q($m, "DELETE FROM oc_attribute WHERE attribute_id=$s");
    return true;
}

// ---- backup of everything the run may touch: group-8 card rows, attributes, DAE rows
$A0 = attrs($m);
if ($o['apply']) {
    $in = implode(',', array_keys($A0));
    $bk = array('product_attribute' => rows($m, "SELECT * FROM oc_product_attribute WHERE attribute_id IN ($in)"),
                'attribute' => rows($m, "SELECT * FROM oc_attribute WHERE attribute_id IN ($in)"),
                'attribute_description' => rows($m, "SELECT * FROM oc_attribute_description WHERE attribute_id IN ($in)"), 'dae' => array());
    foreach (array('oc_dae_attribute', 'oc_dae_attribute_description', 'oc_dae_attribute_value', 'oc_dae_attribute_value_description', 'oc_dae_category', 'oc_dae_view_attribute_in_category') as $tb)
        $bk['dae'][$tb] = rows($m, "SELECT * FROM $tb");
    $bk['dae']['oc_dae_attribute_value_category'] = rows($m, "SELECT * FROM oc_dae_attribute_value_category");
    $b = "$bdir/attr_rest_before_" . date('Ymd_His') . '.json';
    file_put_contents($b, json_encode($bk, JSON_UNESCAPED_UNICODE)) or fail("cannot write $b");
    echo "backup: $b (", count($bk['product_attribute']), " card rows)\n";
}
$chk0 = checks($m);
q($m, 'START TRANSACTION');
try {
    // ---- 1. alias
    $P = pair_ids($A0);
    foreach ($A0 as $s => $a) {
        $f = attr_pair_alias(array('name_ru' => $a['ru'], 'name_uk' => $a['uk'], 'text_ru' => '', 'text_uk' => ''));
        $tk = attr_pair_key($f['name_ru'], $f['name_uk']);
        if ($tk === $a['key']) continue;
        if (!isset($P[$tk])) throw new RuntimeException("alias target missing: {$f['name_ru']} / {$f['name_uk']}");
        $t = $P[$tk];
        foreach (rows($m, "SELECT DISTINCT product_id FROM oc_product_attribute WHERE attribute_id=$s") as $r) {
            $pid = (int)$r['product_id']; $L = card_rows($m, $pid, $s);
            $g = attr_pair_alias(array('name_ru' => $a['ru'], 'name_uk' => $a['uk'], 'text_ru' => oc_plain($L[2] ?? ''), 'text_uk' => oc_plain($L[3] ?? '')));
            $res = move_row($m, $pid, $s, $t, $g['text_ru'], $g['text_uk']);
            $st[$res === 'moved' ? 'alias_rows_moved' : ($res === 'same' ? 'alias_rows_dropped_same' : 'alias_conflicts')]++;
            $flow["alias #$s {$a['ru']} -> #$t {$A0[$t]['ru']}"][] = $g['text_ru'] . ($res !== 'moved' ? " [$res]" : '');
        }
        if (!isset($ref[$s]) && drop_attr($m, $s, $t)) $st['alias_attrs_deleted']++;
    }

    // ---- 2. fold
    $A = attrs($m); $P = pair_ids($A); $S = attr_unit_siblings($m);
    foreach ($A as $p => $a) {
        list($br, $cr) = name_unit($a['ru'], 2); list($bu, $cu) = name_unit($a['uk'], 3);
        if ($cr !== '' || $cu !== '' || !$a['used']) continue;
        if (empty($S[attr_key($br) . '|' . attr_loose_key($bu)])) continue;
        $to = array();
        foreach (rows($m, "SELECT DISTINCT product_id FROM oc_product_attribute WHERE attribute_id=$p") as $r) {
            $pid = (int)$r['product_id']; $L = card_rows($m, $pid, $p);
            if (!isset($L[2], $L[3])) continue;
            $x = array('name_ru' => $a['ru'], 'name_uk' => $a['uk'], 'text_ru' => oc_plain($L[2]), 'text_uk' => oc_plain($L[3]));
            $f = attr_unit_fold($x, $S, cat_of($m, $pid));
            $tk = attr_pair_key($f['name_ru'], $f['name_uk']);
            if ($tk === $a['key']) continue;
            if (!isset($P[$tk])) throw new RuntimeException("fold target missing: {$f['name_ru']} / {$f['name_uk']}");
            $t = $P[$tk];
            $res = move_row($m, $pid, $p, $t, $f['text_ru'], $f['text_uk']);
            $st[$res === 'moved' ? 'fold_rows_moved' : ($res === 'same' ? 'fold_rows_dropped_same' : 'fold_conflicts')]++;
            if ($res === 'conflict' && count($conf) < 40) $conf[] = "$pid #$p {$a['ru']}: {$x['text_ru']} vs #$t {$A[$t]['ru']}: " . oc_plain(card_rows($m, $pid, $t)[2] ?? '');
            if ($res !== 'conflict') $to[$t] = ($to[$t] ?? 0) + 1;
            $flow["fold #$p {$a['ru']} -> #$t {$A[$t]['ru']}"][] = $x['text_ru'] . ' => ' . $f['text_ru'] . ' | ' . cat_of($m, $pid);
        }
        if ($to && !isset($ref[$p])) { arsort($to); if (drop_attr($m, $p, key($to))) $st['fold_attrs_deleted']++; }
    }

    // ---- 3. empty card rows (all languages empty)
    foreach (rows($m, "SELECT pa.product_id, pa.attribute_id FROM oc_product_attribute pa JOIN oc_attribute a ON a.attribute_id=pa.attribute_id AND a.attribute_group_id=8
                       GROUP BY pa.product_id, pa.attribute_id HAVING SUM(TRIM(REPLACE(pa.text, '&nbsp;', ' '))<>'')=0") as $r) {
        q($m, "DELETE FROM oc_product_attribute WHERE product_id={$r['product_id']} AND attribute_id={$r['attribute_id']}");
        $st['empty_rows_deleted']++;
    }

    // ---- 4. unused attributes
    foreach (rows($m, "SELECT a.attribute_id id FROM oc_attribute a WHERE a.attribute_group_id=8 AND NOT EXISTS (SELECT 1 FROM oc_product_attribute pa WHERE pa.attribute_id=a.attribute_id)") as $r) {
        $id = (int)$r['id']; if (isset($ref[$id])) continue;
        foreach (rows($m, "SELECT attribute_value_id v FROM oc_dae_attribute_value WHERE attribute_id=$id") as $v) {
            q($m, "DELETE FROM oc_dae_attribute_value_category WHERE attribute_value_id={$v['v']}");
            q($m, "DELETE FROM oc_dae_attribute_value_description WHERE attribute_value_id={$v['v']}");
        }
        foreach (array('oc_dae_attribute_value', 'oc_dae_attribute_value_description', 'oc_dae_attribute', 'oc_dae_attribute_description', 'oc_dae_category', 'oc_dae_view_attribute_in_category') as $tb) {
            q($m, "DELETE FROM $tb WHERE attribute_id=$id"); $st['unused_dae_rows'] += $m->affected_rows;
        }
        q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$id"); q($m, "DELETE FROM oc_attribute WHERE attribute_id=$id");
        $st['unused_attrs_deleted']++;
    }

    // ---- checks: none of these may grow (orphan rows of the long-deleted attribute 1969 and one-language INTERTOOL rows predate the run)
    $chk = checks($m);
    foreach ($chk as $k => $v) $chk[$k] = "$chk0[$k] -> $v";
    $st['checks'] = $chk;
    echo json_encode($st, JSON_UNESCAPED_UNICODE), "\n";
    if ($conf) { echo "conflicts (kept both):\n"; foreach ($conf as $c) echo "  $c\n"; }
    uasort($flow, function ($x, $y) { return count($y) <=> count($x); });
    $fh = fopen("$bdir/units_rest_flow_" . ($o['apply'] ? 'apply' : 'dry') . '_' . $m->db_name . '.txt', 'w');
    foreach ($flow as $k => $v) { $line = count($v) . " $k :: " . implode(' || ', array_slice(array_unique($v), 0, 12)) . "\n"; fwrite($fh, $line); }
    fclose($fh);
    foreach (array_slice($flow, 0, $o['show'], true) as $k => $v) echo '  ', count($v), " $k :: ", implode(' || ', array_slice(array_unique($v), 0, 6)), "\n";
    foreach (checks($m) as $k => $v) if ($v > $chk0[$k]) throw new RuntimeException("check $k grew: {$chk0[$k]} -> $v");
    if (!$o['apply']) { q($m, 'ROLLBACK'); echo "dry-run (rolled back)\n"; exit(0); }
    q($m, 'COMMIT');
    echo "committed\n";
} catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
