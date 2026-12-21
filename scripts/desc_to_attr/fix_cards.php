<?php
/**
 * Apply a reviewed list of card corrections (fix_*.tsv, built by fix_*_build.py) on one DB. lsphp74.
 *
 *   apply    --config=<config.php> --ops=<fix.tsv> --save=<dir> [--dry]
 *   rollback --config=<config.php> --journal=<dir>/fix_journal_<ts>.json
 *
 * Ops (TSV columns: op pid lang_or_attr idx old new_ru_or_new new_uk why):
 *   li   pid lang idx old new   - <li> number idx of language lang must read exactly old (plain text); its content becomes new
 *   drop pid 2 idx old          - <li> number idx is removed in RU and UK (RU must read old); an emptied list goes with its heading
 *   attr pid name - - ru uk     - the card's group-8 attribute with this RU name (exactly one) gets new RU and UK texts
 *   add  pid name - - ru uk     - the existing group-8 attribute with this RU name is added to the card (the card must not have it)
 *   del  pid name               - the card's attribute with this RU name (exactly one) is removed from the card
 *   move pid name new_name - ru uk - the card's attribute "name" is replaced by the existing attribute "new_name" with texts ru/uk
 * Every op is checked against the live rows before anything is written; one failed check stops the whole run.
 * Descriptions keep their storage form (plain/escaped), attribute texts are stored the admin way (oc()).
 */
require_once __DIR__ . '/desc_to_attr.php';

function ops_load($f) {
    $O = array();
    foreach (array_slice(file($f, FILE_IGNORE_NEW_LINES), 1) as $x) {
        if (trim($x) === '') continue;
        $c = array_pad(explode("\t", $x), 8, '');
        $O[(int)$c[1]][] = array('op' => $c[0], 'a' => $c[2], 'idx' => $c[3], 'old' => $c[4], 'new' => $c[5], 'uk' => $c[6], 'why' => $c[7]);
    }
    return $O;
}

/** Card attributes by RU name key -> attribute ids. */
function card_attr_ids($m, $pid, $name) {
    $ids = array();
    foreach (rows($m, "SELECT DISTINCT pa.attribute_id id, ad.name FROM oc_product_attribute pa JOIN oc_attribute a ON a.attribute_id=pa.attribute_id AND a.attribute_group_id=" . ATTR_GROUP_ID . "
                       JOIN oc_attribute_description ad ON ad.attribute_id=pa.attribute_id AND ad.language_id=2 WHERE pa.product_id=" . (int)$pid) as $r)
        if (attr_key($r['name']) === attr_key($name)) $ids[] = (int)$r['id'];
    return $ids;
}

/** New descriptions of one card after its li/drop ops, or throws. */
function card_desc($sn, $ops) {
    $D = array();
    foreach (array(2, 3) as $l) {
        list($form, $html) = desc_open($sn['desc'][$l]);
        if ($form === null) throw new RuntimeException("lang $l: $html");
        $D[$l] = array('form' => $form, 'html' => $html);
    }
    $drops = array();
    foreach ($ops as $o) {
        if ($o['op'] === 'li') {
            $l = (int)$o['a']; $li = lis($D[$l]['html']); $i = (int)$o['idx'];
            if (!isset($li[$i]) || plain_text($li[$i][2]) !== $o['old']) throw new RuntimeException("li $l/$i is not \"$o[old]\"");
            $new = preg_replace('#^(<li\b[^>]*>).*(</li>)#is', '${1}' . str_replace(array('\\', '$'), array('\\\\', '\$'), htmlspecialchars($o['new'], ENT_NOQUOTES, 'UTF-8', false)) . '$2', $li[$i][0]);
            if ($new === null || $new === $li[$i][0]) throw new RuntimeException("li $l/$i: replace failed");
            $D[$l]['html'] = substr($D[$l]['html'], 0, $li[$i][1]) . $new . substr($D[$l]['html'], $li[$i][1] + strlen($li[$i][0]));
        } elseif ($o['op'] === 'drop') $drops[] = $o;
    }
    if ($drops) {
        $li = array(2 => lis($D[2]['html']), 3 => lis($D[3]['html']));
        if (count($li[2]) !== count($li[3])) throw new RuntimeException('RU and UK list counts differ');
        $cuts = array(2 => array(), 3 => array());
        foreach ($drops as $o) {
            $i = (int)$o['idx'];
            if (!isset($li[2][$i]) || plain_text($li[2][$i][2]) !== $o['old']) throw new RuntimeException("drop $i is not \"$o[old]\"");
            foreach (array(2, 3) as $l) $cuts[$l][$li[$l][$i][1]] = strlen($li[$l][$i][0]);
        }
        foreach (array(2, 3) as $l) $D[$l]['html'] = cut($D[$l]['html'], $cuts[$l]);
    }
    return array(2 => desc_close($D[2]['form'], $D[2]['html']), 3 => desc_close($D[3]['form'], $D[3]['html']));
}

function fix_apply($o) {
    $O = ops_load(need($o, 'ops'));
    $m = db_connect(need($o, 'config'));
    $save = need($o, 'save'); if (!is_dir($save) && !mkdir($save, 0775, true)) fail("cannot create $save");
    $idx = attr_index($m);
    // check every op on the live rows and prepare the writes; nothing is written until all checks pass
    $W = array(); $before = array(); $err = array();
    foreach ($O as $pid => $ops) {
        $sn = snap($m, $pid); $before[$pid] = $sn;
        try {
            $w = array('desc' => null, 'attr' => array(), 'add' => array(), 'del' => array());
            if (array_filter($ops, function ($x) { return $x['op'] === 'li' || $x['op'] === 'drop'; })) $w['desc'] = card_desc($sn, $ops);
            foreach ($ops as $x) {
                if ($x['op'] === 'attr') {
                    $ids = card_attr_ids($m, $pid, $x['a']);
                    if (count($ids) !== 1) throw new RuntimeException("attribute \"$x[a]\": " . count($ids) . ' on the card');
                    $w['attr'][] = array($ids[0], $x['new'], $x['uk']);
                } elseif ($x['op'] === 'add') {
                    $k = attr_key($x['a']);
                    if (empty($idx['ru'][$k])) throw new RuntimeException("attribute \"$x[a]\" not found");
                    $aid = $idx['ru'][$k][0];
                    if (card_attr_ids($m, $pid, $x['a'])) throw new RuntimeException("card already has \"$x[a]\"");
                    $w['add'][] = array($aid, $x['new'], $x['uk']);
                } elseif ($x['op'] === 'del' || $x['op'] === 'move') {
                    $ids = card_attr_ids($m, $pid, $x['a']);
                    if (count($ids) !== 1) throw new RuntimeException("attribute \"$x[a]\": " . count($ids) . ' on the card');
                    $w['del'][] = $ids[0];
                    if ($x['op'] === 'move') {
                        $k = attr_key($x['idx']);
                        if (empty($idx['ru'][$k])) throw new RuntimeException("attribute \"$x[idx]\" not found");
                        if (card_attr_ids($m, $pid, $x['idx'])) throw new RuntimeException("card already has \"$x[idx]\"");
                        $w['add'][] = array($idx['ru'][$k][0], $x['new'], $x['uk']);
                    }
                } elseif (!in_array($x['op'], array('li', 'drop'), true)) throw new RuntimeException("unknown op $x[op]");
                if ($x['op'] === 'li') $chk = (int)$x['a'] === 2 ? array($x['new'], 'x') : array('x', $x['new']);
                elseif ($x['op'] === 'drop' || $x['op'] === 'del') $chk = null;
                else $chk = array($x['new'], $x['uk']);
                if ($chk && ($why = row_defect(array('name_ru' => 'x', 'name_uk' => 'x', 'text_ru' => $chk[0], 'text_uk' => $chk[1])))) throw new RuntimeException("\"$x[new]\" / \"$x[uk]\": $why");
            }
            $W[$pid] = $w;
        } catch (RuntimeException $ex) { $err[] = "card $pid: " . $ex->getMessage(); }
    }
    if ($err) fail(count($err) . " ops failed their check, nothing written:\n" . implode("\n", $err));
    say(count($W) . ' cards checked: ' . array_sum(array_map(function ($w) { return $w['desc'] ? 1 : 0; }, $W)) . ' descriptions, '
        . array_sum(array_map(function ($w) { return count($w['attr']); }, $W)) . ' attribute updates, ' . array_sum(array_map(function ($w) { return count($w['add']); }, $W)) . ' attribute rows added');
    if (isset($o['dry'])) return;
    $ts = date('Ymd_His');
    file_put_contents("$save/fix_before_$ts.json", json_encode($before, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
    q($m, 'START TRANSACTION');
    try {
        foreach ($W as $pid => $w) {
            if ($w['desc']) foreach (array(2, 3) as $l) q($m, "UPDATE oc_product_description SET description=" . e($m, $w['desc'][$l]) . " WHERE product_id=$pid AND language_id=$l");
            foreach ($w['attr'] as $a) foreach (array(2 => $a[1], 3 => $a[2]) as $l => $t) {
                q($m, "UPDATE oc_product_attribute SET text=" . e($m, oc($t)) . " WHERE product_id=$pid AND attribute_id=$a[0] AND language_id=$l");
                if ($m->affected_rows > 1) throw new RuntimeException("card $pid attribute $a[0] lang $l: $m->affected_rows rows");
            }
            foreach ($w['del'] as $aid) q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid");
            foreach ($w['add'] as $a) attr_write_row($m, $pid, $a[0], $a[1], $a[2]);
        }
        foreach ($W as $pid => $w) {   // read back
            if ($w['desc']) foreach (rows($m, "SELECT language_id l, description d FROM oc_product_description WHERE product_id=$pid AND language_id IN (2,3)") as $r)
                if ($r['d'] !== $w['desc'][$r['l']]) throw new RuntimeException("card $pid lang $r[l]: description differs after write");
            foreach (array_merge($w['attr'], $w['add']) as $a) {
                $t = array(); foreach (rows($m, "SELECT language_id l, text FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$a[0] AND language_id IN (2,3)") as $r) $t[(int)$r['l']] = oc_plain($r['text']);
                if (!isset($t[2], $t[3]) || $t[2] !== $a[1] || $t[3] !== $a[2]) throw new RuntimeException("card $pid attribute $a[0]: texts differ after write");
            }
        }
        q($m, 'COMMIT');
    } catch (Throwable $ex) { $m->query('ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
    $J = array('db' => $m->db_name, 'ts' => $ts, 'after' => array(), 'added' => array(), 'deleted' => array());
    foreach ($W as $pid => $w) { $J['after'][$pid] = snap($m, $pid)['md5']; foreach ($w['add'] as $a) $J['added'][] = array($pid, $a[0]); foreach ($w['del'] as $aid) $J['deleted'][] = array($pid, $aid); }
    file_put_contents("$save/fix_journal_$ts.json", json_encode($J, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
    say("applied; journal $save/fix_journal_$ts.json");
}

function fix_rollback($o) {
    $jf = need($o, 'journal'); $J = json_decode(file_get_contents($jf), true); if ($J && !isset($J['deleted'])) $J['deleted'] = array();
    $B = json_decode(file_get_contents(dirname($jf) . "/fix_before_$J[ts].json"), true);
    if (!$J || !$B) fail('journal or backup missing');
    $m = db_connect(need($o, 'config'));
    if ($m->db_name !== $J['db']) fail('journal is for another DB');
    $moved = array(); foreach ($J['after'] as $pid => $md5) if (snap($m, $pid)['md5'] !== $md5) $moved[] = $pid;
    if ($moved) fail(count($moved) . ' cards changed after the fix (' . implode(',', array_slice($moved, 0, 20)) . '): restore them by hand from the backup');
    q($m, 'START TRANSACTION');
    try {
        foreach ($J['added'] as $x) q($m, "DELETE FROM oc_product_attribute WHERE product_id=" . (int)$x[0] . " AND attribute_id=" . (int)$x[1]);
        foreach ($J['deleted'] as $x) foreach ($B[$x[0]]['attrs'] as $r) if ((int)$r['attribute_id'] === (int)$x[1])
            q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES (" . (int)$x[0] . ", " . (int)$x[1] . ", " . (int)$r['language_id'] . ", " . e($m, $r['text']) . ")");
        foreach ($B as $pid => $sn) {
            foreach ($sn['desc'] as $l => $d) q($m, "UPDATE oc_product_description SET description=" . e($m, $d) . " WHERE product_id=" . (int)$pid . " AND language_id=" . (int)$l);
            foreach ($sn['attrs'] as $r) q($m, "UPDATE oc_product_attribute SET text=" . e($m, $r['text']) . " WHERE product_id=" . (int)$pid . " AND attribute_id=" . (int)$r['attribute_id'] . " AND language_id=" . (int)$r['language_id']);
            if (snap($m, $pid)['md5'] !== $sn['md5']) throw new RuntimeException("card $pid differs from the backup after rollback");
        }
        q($m, 'COMMIT');
    } catch (Throwable $ex) { $m->query('ROLLBACK'); fail('rollback aborted: ' . $ex->getMessage()); }
    say('rolled back ' . count($B) . ' cards');
}

$o = opts();
if ($o['_cmd'] === 'apply') fix_apply($o);
elseif ($o['_cmd'] === 'rollback') fix_rollback($o);
else fail('usage: apply|rollback (see the header)');
