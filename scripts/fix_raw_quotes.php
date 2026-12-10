<?php
/**
 * Raw double quotes in admin-edited text fields.
 *
 * OpenCart stores admin input through htmlspecialchars(ENT_COMPAT), and the admin forms print name,
 * meta_title, tag and attribute names into <input value="..."> unescaped. Rows written straight to the DB
 * with a raw " (inch sign, 1/2") lose everything after the quote at the next admin save.
 *
 *   apply    --config=<config.php> --restore=<json> --journal=<json> [--dry-run]
 *   rollback --config=<config.php> --journal=<json> [--dry-run]
 *
 * apply, in one transaction:
 *   1. restore: rows already cut by an admin save get their full value back. restore.json rows are
 *      {product_id, language_id, field, expect, value}. A row is restored only when the current value equals
 *      `expect`; a row that already holds `value` (raw or escaped) is skipped; anything else aborts.
 *   2. encode: oc_product_description name / meta_title / tag and oc_attribute_description name that hold a
 *      raw " are re-encoded exactly like OpenCart's Request (no double encoding).
 * The journal keeps before/after of every changed cell. rollback writes `before` back only where the cell
 * still holds `after`, so later admin edits are never overwritten.
 *
 * Run with lsphp74.
 */
require_once __DIR__ . '/lib/import_common.php';

const PD_FIELDS = array('name' => 255, 'meta_title' => 255, 'tag' => 0);

/** meta_title is trimmed to fit its column; name overflow aborts the run. */
function enc($field, $raw) { return $field === 'meta_title' ? oc_fit($raw, 255) : oc($raw); }

/** Update one cell, checking the old value inside the WHERE so a concurrent change aborts the run. */
function set_cell($m, $table, $key, $field, $before, $after, &$journal) {
    $where = array();
    foreach ($key as $k => $v) $where[] = "$k=" . (int)$v;
    q($m, "UPDATE $table SET $field=" . e($m, $after) . " WHERE " . implode(' AND ', $where) . " AND BINARY $field=BINARY " . e($m, $before));
    if ($m->affected_rows != 1) throw new RuntimeException("$table " . json_encode($key) . " $field: update affected {$m->affected_rows} rows");
    $journal[] = array('table' => $table, 'key' => $key, 'field' => $field, 'before' => $before, 'after' => $after);
}

function cmd_apply($o) {
    $restore = json_decode(file_get_contents(need($o, 'restore')), true);
    if (!is_array($restore)) fail('bad restore file');
    $journal_file = need($o, 'journal');
    $dry = isset($o['dry-run']);
    if (!$dry && file_exists($journal_file)) fail("journal $journal_file already exists");
    $m = db_connect(need($o, 'config'));
    say('DB=' . $m->db_name . ($dry ? ' (dry run)' : ''));
    $journal = array();
    $stat = array('restored' => 0, 'restore_skipped' => 0);
    q($m, 'START TRANSACTION');
    try {
        // 1. restore cut values
        foreach ($restore as $r) {
            $pid = (int)$r['product_id']; $lang = (int)$r['language_id']; $f = $r['field'];
            if (!isset(PD_FIELDS[$f])) throw new RuntimeException("restore: field $f not allowed");
            $cur = rows($m, "SELECT $f v FROM oc_product_description WHERE product_id=$pid AND language_id=$lang FOR UPDATE");
            if (!$cur) throw new RuntimeException("restore: $pid/$lang not found");
            $cur = $cur[0]['v'];
            if ($cur === $r['value'] || $cur === enc($f, $r['value'])) { $stat['restore_skipped']++; continue; }
            if ($cur !== $r['expect']) throw new RuntimeException("restore: $pid/$lang $f is '$cur', expected '{$r['expect']}'");
            set_cell($m, 'oc_product_description', array('product_id' => $pid, 'language_id' => $lang), $f, $cur, enc($f, $r['value']), $journal);
            say("  restore $pid/$lang $f: '$cur' -> '" . enc($f, $r['value']) . "'");
            $stat['restored']++;
        }
        // 2. encode raw quotes
        foreach (PD_FIELDS as $f => $max) {
            $n = 0;
            foreach (rows($m, "SELECT product_id, language_id, $f v FROM oc_product_description WHERE $f LIKE '%\"%' FOR UPDATE") as $r) {
                $after = enc($f, $r['v']);
                if ($max && mb_strlen($after) > $max) throw new RuntimeException("{$r['product_id']}/{$r['language_id']} $f would be " . mb_strlen($after) . " chars");
                set_cell($m, 'oc_product_description', array('product_id' => $r['product_id'], 'language_id' => $r['language_id']), $f, $r['v'], $after, $journal);
                $n++;
            }
            $stat["product_description.$f"] = $n;
        }
        $n = 0;
        foreach (rows($m, "SELECT attribute_id, language_id, name v FROM oc_attribute_description WHERE name LIKE '%\"%' FOR UPDATE") as $r) {
            $after = oc($r['v']);
            if (mb_strlen($after) > 64) throw new RuntimeException("attribute {$r['attribute_id']}/{$r['language_id']} would be " . mb_strlen($after) . " chars");
            set_cell($m, 'oc_attribute_description', array('attribute_id' => $r['attribute_id'], 'language_id' => $r['language_id']), 'name', $r['v'], $after, $journal);
            say("  attribute {$r['attribute_id']}/{$r['language_id']}: '{$r['v']}' -> '$after'");
            $n++;
        }
        $stat['attribute_description.name'] = $n;
        // nothing raw may remain
        $left = rows($m, "SELECT (SELECT COUNT(*) FROM oc_product_description WHERE name LIKE '%\"%' OR meta_title LIKE '%\"%' OR tag LIKE '%\"%') pd,
                                 (SELECT COUNT(*) FROM oc_attribute_description WHERE name LIKE '%\"%') ad");
        if ($left[0]['pd'] || $left[0]['ad']) throw new RuntimeException('raw quotes left: ' . json_encode($left[0]));
        foreach ($stat as $k => $v) say("$k: $v");
        say('cells changed: ' . count($journal) . ', products touched: ' . count(array_unique(array_map(function ($j) { return isset($j['key']['product_id']) ? $j['key']['product_id'] : 'a' . $j['key']['attribute_id']; }, $journal))));
        if ($dry) { q($m, 'ROLLBACK'); say('dry run: rolled back'); return; }
        if (file_put_contents($journal_file, json_encode(array('db' => $m->db_name, 'at' => date('c'), 'cells' => $journal), JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE)) === false) throw new RuntimeException('cannot write journal');
        q($m, 'COMMIT');
        say('committed; journal ' . $journal_file);
    } catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
}

function cmd_rollback($o) {
    $j = json_decode(file_get_contents(need($o, 'journal')), true);
    if (!$j || !isset($j['cells'])) fail('bad journal');
    $dry = isset($o['dry-run']);
    $m = db_connect(need($o, 'config'));
    if ($m->db_name !== $j['db']) fail("journal is for {$j['db']}, config is {$m->db_name}");
    say('DB=' . $m->db_name . ($dry ? ' (dry run)' : ''));
    $done = 0; $kept = 0; $dummy = array();
    q($m, 'START TRANSACTION');
    try {
        foreach (array_reverse($j['cells']) as $c) {
            $where = array();
            foreach ($c['key'] as $k => $v) $where[] = "$k=" . (int)$v;
            $cur = rows($m, "SELECT {$c['field']} v FROM {$c['table']} WHERE " . implode(' AND ', $where) . " FOR UPDATE");
            if (!$cur || $cur[0]['v'] !== $c['after']) { $kept++; say("  kept (changed since): {$c['table']} " . json_encode($c['key']) . " {$c['field']}"); continue; }
            set_cell($m, $c['table'], $c['key'], $c['field'], $c['after'], $c['before'], $dummy);
            $done++;
        }
        say("reverted: $done, kept: $kept");
        if ($dry) { q($m, 'ROLLBACK'); say('dry run: rolled back'); return; }
        q($m, 'COMMIT');
        say('committed');
    } catch (Exception $ex) { q($m, 'ROLLBACK'); fail('rolled back: ' . $ex->getMessage()); }
}

$o = opts();
switch ($o['_cmd']) {
    case 'apply': cmd_apply($o); break;
    case 'rollback': cmd_rollback($o); break;
    default: fail('usage: apply | rollback (see header)');
}
