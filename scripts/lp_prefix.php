<?php
/**
 * Stage 1 of unifying supplier codes (director, 2026-12-13): the codes of 12 LP suppliers get the prefix "LP-" in
 * oc_product.upc. MIE0155 -> LP-MIE0155, RB-1034 -> LP-RB-1034, 1MIE0156 -> 1LP-MIE0156 (the leading 1 marks a card
 * unhooked from a feed and stays first), urz0573 -> LP-URZ0573 (prefix upper-cased, the rest kept as is).
 * Only whole codes that start with one of the prefixes change; DVS-LP-MIE0066, LP-MIE0144 and the like stay.
 * A code whose new form already exists on another card is skipped and reported.
 *
 * Two duplicate cards are retired in the same transaction (decided 2026-12-13/14): status 0, seo keywords -> 301 to the
 * kept twin (SEO URL Generator table), related links and missing categories moved to the twin, as in
 * hoegert_twins_redirect.php. The retired 897574 also loses MIE0383, the code of its live twin 7790515.
 *
 * Usage (lsphp74):
 *   scripts/lp_prefix.php widen    --config=<config.php>                 upc varchar(25) -> varchar(32), DDL, run once
 *   scripts/lp_prefix.php plan     --config=<config.php> --csv=<out.csv>  read only, what apply would do
 *   scripts/lp_prefix.php apply    --config=<config.php> --journal=<new.json> [--dry-run]
 *   scripts/lp_prefix.php rollback --config=<config.php> --journal=<journal.json> [--dry-run]
 * SalesDrive gets the new barcodes only through salesdrive_push.php (prod), the DB writes here never reach it.
 */
require_once __DIR__ . '/lib/import_common.php';

const LP_PREFIXES = 'MIE|URZ|CHE|KAB|RB|LUT|NAR|AVD|BAT|KRO|KPO|ZAR';
const UPC_LEN = 32;
// retired card => [its upc now, its upc after, kept twin, twin upc now]
$TWINS = array(
    7793439 => array('RB-1040', 'RB-1040', 7807119, 'LP-RB-1040'),
    897574 => array('1EMT-12-1009B, MIE0383', '1EMT-12-1009B', 7790515, 'MIE0383'),
);

/** New form of one code, or null when it is not an LP code. */
function lp_code($code) {
    if (!preg_match('/^(1?)(' . LP_PREFIXES . ')(?![A-Za-z])(.*)$/i', $code, $m)) return null;
    return $m[1] . 'LP-' . strtoupper($m[2]) . $m[3];
}

/** Rename inside one upc value; separators and code order are kept. Returns [new upc, notes]. */
function lp_upc($upc, $pid, $owners) {
    $parts = preg_split('/(\s*,\s*)/', $upc, -1, PREG_SPLIT_DELIM_CAPTURE);
    $notes = array();
    foreach ($parts as $i => $p) {
        if ($i % 2) continue; // separator
        $lead = substr($p, 0, strlen($p) - strlen(ltrim($p)));
        $new = lp_code(ltrim($p));
        if ($new === null) continue;
        $others = array_diff(isset($owners[strtoupper($new)]) ? $owners[strtoupper($new)] : array(), array($pid));
        if ($others) { $notes[] = ltrim($p) . " skipped: $new is on " . implode('/', $others); continue; }
        $parts[$i] = $lead . $new;
    }
    return array(implode('', $parts), $notes);
}

/** code (upper case) => product ids, over the whole table. */
function code_owners($m) {
    $own = array();
    foreach (rows($m, "SELECT product_id, upc FROM oc_product WHERE upc <> ''") as $r)
        foreach (preg_split('/\s*,\s*/', trim($r['upc'])) as $c) if ($c !== '') $own[strtoupper($c)][] = (int)$r['product_id'];
    return $own;
}

function upc_len($m) {
    $c = rows($m, "SHOW COLUMNS FROM oc_product LIKE 'upc'");
    return preg_match('/^varchar\((\d+)\)$/', $c[0]['Type'], $x) ? (int)$x[1] : 0;
}

/** Retire the duplicates. Returns journal items; throws when the data is not what the decision was made on. */
function retire_twins($m, $TWINS) {
    $items = array();
    foreach ($TWINS as $pid => $t) {
        list($dupUpc, $dupNew, $tid, $twinUpc) = $t;
        $d = rows($m, "SELECT upc, status FROM oc_product WHERE product_id=$pid FOR UPDATE");
        if (!$d || $d[0]['upc'] !== $dupUpc) throw new RuntimeException("$pid: upc is not '$dupUpc'");
        $tw = rows($m, "SELECT upc, status FROM oc_product WHERE product_id=$tid");
        if (!$tw || $tw[0]['upc'] !== $twinUpc || $tw[0]['status'] != 1) throw new RuntimeException("$pid: twin $tid is not an enabled '$twinUpc'");
        $seo = rows($m, "SELECT * FROM oc_seo_url WHERE query='product_id=$pid'");
        $tseo = array();
        foreach (rows($m, "SELECT store_id, language_id, keyword FROM oc_seo_url WHERE query='product_id=$tid'") as $r) $tseo[$r['store_id']][$r['language_id']] = $r['keyword'];
        $redir = array();
        foreach ($seo as $s) {
            if (!isset($tseo[$s['store_id']][$s['language_id']])) throw new RuntimeException("$pid: twin $tid has no keyword for store {$s['store_id']} lang {$s['language_id']}");
            if (rows($m, "SELECT 1 FROM oc_seo_url_generator_redirects WHERE seo_url_old=" . e($m, $s['keyword']) . " AND store_id=" . (int)$s['store_id']))
                throw new RuntimeException("$pid: redirect for {$s['keyword']} already exists");
            q($m, "INSERT INTO oc_seo_url_generator_redirects SET store_id=" . (int)$s['store_id'] . ", language_id=" . (int)$s['language_id']
                . ", seo_url_old=" . e($m, $s['keyword']) . ", seo_url_actual=" . e($m, $tseo[$s['store_id']][$s['language_id']]) . ", query='product_id=$tid'");
            $redir[] = (int)$m->insert_id;
        }
        q($m, "DELETE FROM oc_seo_url WHERE query='product_id=$pid'");
        q($m, "UPDATE oc_product SET status=0, upc=" . e($m, $dupNew) . ", date_modified=NOW() WHERE product_id=$pid");
        $cats = array();
        foreach (rows($m, "SELECT category_id FROM oc_product_to_category WHERE product_id=$pid AND category_id NOT IN (SELECT category_id FROM oc_product_to_category WHERE product_id=$tid)") as $r) {
            q($m, "INSERT INTO oc_product_to_category SET product_id=$tid, category_id=" . (int)$r['category_id']);
            $cats[] = (int)$r['category_id'];
        }
        $rel = array();
        foreach (rows($m, "SELECT product_id, related_id FROM oc_product_related WHERE product_id=$pid OR related_id=$pid") as $r) {
            $a = (int)$r['product_id'] == $pid ? $tid : (int)$r['product_id'];
            $b = (int)$r['related_id'] == $pid ? $tid : (int)$r['related_id'];
            if ($a == $b || rows($m, "SELECT 1 FROM oc_product_related WHERE product_id=$a AND related_id=$b")) continue;
            q($m, "INSERT INTO oc_product_related SET product_id=$a, related_id=$b");
            $rel[] = array($a, $b);
        }
        $items[] = array('product_id' => $pid, 'twin_id' => $tid, 'old_status' => (int)$d[0]['status'], 'old_upc' => $dupUpc, 'new_upc' => $dupNew,
            'seo_rows' => $seo, 'redirect_ids' => $redir, 'added_categories' => $cats, 'added_related' => $rel);
        say("  retire $pid -> $tid: status {$d[0]['status']} -> 0, upc '$dupUpc' -> '$dupNew', " . count($seo) . ' keywords -> 301, categories added: '
            . (implode(',', $cats) ?: '-') . ', related links added: ' . count($rel));
    }
    return $items;
}

/** Rename pass over the whole table. Returns [changes, notes]; writes when $write. */
function rename_all($m, $write) {
    $own = code_owners($m);
    $changes = array(); $notes = array();
    foreach (rows($m, "SELECT product_id, sku, status, upc FROM oc_product WHERE upc <> '' ORDER BY product_id") as $r) {
        $pid = (int)$r['product_id'];
        list($new, $n) = lp_upc($r['upc'], $pid, $own);
        foreach ($n as $x) $notes[] = "$pid: $x";
        if ($new === $r['upc']) continue;
        if (mb_strlen($new) > UPC_LEN) throw new RuntimeException("$pid: '$new' is longer than " . UPC_LEN);
        $changes[] = array('product_id' => $pid, 'sku' => $r['sku'], 'status' => (int)$r['status'], 'old_upc' => $r['upc'], 'new_upc' => $new);
        if ($write) q($m, "UPDATE oc_product SET upc=" . e($m, $new) . " WHERE product_id=$pid AND upc=" . e($m, $r['upc']));
    }
    return array($changes, $notes);
}

$o = opts();
$cmd = $o['_cmd'];
$m = db_connect(need($o, 'config'), $cmd === 'plan');
say("DB={$m->db_name} cmd=$cmd" . (isset($o['dry-run']) ? ' (dry run)' : ''));

if ($cmd === 'widen') {
    $col = rows($m, "SHOW FULL COLUMNS FROM oc_product LIKE 'upc'")[0];
    if (upc_len($m) >= UPC_LEN) { say("upc is already {$col['Type']}"); exit(0); }
    if ($col['Null'] !== 'NO' || $col['Extra'] !== '') fail('unexpected upc column: ' . json_encode($col));
    // keep the definition: NOT NULL, same collation, the same default or none (OpenCart stock has none)
    q($m, "ALTER TABLE oc_product MODIFY upc varchar(" . UPC_LEN . ") COLLATE {$col['Collation']} NOT NULL"
        . ($col['Default'] === null ? '' : ' DEFAULT ' . e($m, $col['Default'])));
    say("upc {$col['Type']} -> " . rows($m, "SHOW COLUMNS FROM oc_product LIKE 'upc'")[0]['Type']);
    exit(0);
}

if ($cmd === 'plan' || $cmd === 'apply') {
    if (upc_len($m) < UPC_LEN) {
        if ($cmd === 'apply') fail('run widen first: upc is shorter than ' . UPC_LEN);
        say('WARNING: upc is still varchar(' . upc_len($m) . '), apply needs widen first');
    }
    if ($cmd === 'apply' && is_file(need($o, 'journal'))) fail('journal exists: ' . $o['journal']);
    $m->begin_transaction();
    try {
        if ($cmd === 'plan') {
            // retire_twins writes, so plan only checks the twins and simulates their upc change
            foreach ($TWINS as $pid => $t) {
                $d = rows($m, "SELECT upc, status FROM oc_product WHERE product_id=$pid");
                $tw = rows($m, "SELECT upc, status FROM oc_product WHERE product_id={$t[2]}");
                $ok = $d && $d[0]['upc'] === $t[0] && $tw && $tw[0]['upc'] === $t[3] && $tw[0]['status'] == 1;
                say("  retire $pid -> {$t[2]}: " . ($ok ? "ok, upc '{$t[0]}' -> '{$t[1]}', status -> 0" : 'DATA CHANGED, apply would stop'));
            }
            $own = code_owners($m);
            $changes = array(); $notes = array();
            foreach (rows($m, "SELECT product_id, sku, status, upc FROM oc_product WHERE upc <> '' ORDER BY product_id") as $r) {
                $pid = (int)$r['product_id'];
                $upc = isset($TWINS[$pid]) ? $TWINS[$pid][1] : $r['upc'];
                if (isset($TWINS[$pid])) foreach (preg_split('/\s*,\s*/', $r['upc']) as $c) // codes the retired card gives up
                    if (!in_array($c, preg_split('/\s*,\s*/', $upc), true)) $own[strtoupper($c)] = array_diff($own[strtoupper($c)], array($pid));
                list($new, $n) = lp_upc($upc, $pid, $own);
                foreach ($n as $x) $notes[] = "$pid: $x";
                $note = isset($TWINS[$pid]) ? 'retired duplicate, status 0' : '';
                if ($new === $r['upc']) { if ($n) $changes[] = array($pid, $r['sku'], $r['status'], $r['upc'], $new, implode('; ', $n)); continue; }
                if (mb_strlen($new) > UPC_LEN) $note .= ' TOO LONG';
                $changes[] = array($pid, $r['sku'], $r['status'], $r['upc'], $new, trim($note . ' ' . implode('; ', $n)));
            }
            $fh = fopen(need($o, 'csv'), 'w');
            fwrite($fh, "\xEF\xBB\xBF");
            fputcsv($fh, array('product_id', 'sku', 'status', 'upc now', 'upc after', 'note'), ';');
            foreach ($changes as $c) fputcsv($fh, $c, ';');
            fclose($fh);
            $by = array();
            foreach ($changes as $c) foreach (preg_split('/\s*,\s*/', $c[4]) as $x) if (preg_match('/^1?LP-(' . LP_PREFIXES . ')/', $x, $mm) && stripos($c[3], $x) === false) @$by[$mm[1]]++;
            ksort($by);
            say('cards to change: ' . count(array_filter($changes, function ($c) { return $c[3] !== $c[4]; })) . '; codes by prefix: ' . json_encode($by));
            say('max length after: ' . max(array_map(function ($c) { return mb_strlen($c[4]); }, $changes)));
            foreach ($notes as $x) say("  NOTE $x");
            say("csv: {$o['csv']}");
            $m->rollback();
            exit(0);
        }
        $J = array('db' => $m->db_name, 'applied' => date('c'), 'twins' => retire_twins($m, $TWINS));
        list($J['renamed'], $notes) = rename_all($m, true);
        foreach ($notes as $x) say("  NOTE $x");
        say('renamed cards: ' . count($J['renamed']));
        // verify inside the transaction
        $left = rows($m, "SELECT product_id, upc FROM oc_product WHERE upc REGEXP '(^|,)[[:space:]]*1?(" . LP_PREFIXES . ")([^A-Za-z]|$)'");
        say('codes left without LP-: ' . count($left) . ($left ? ' ' . json_encode($left) : ''));
        if (isset($o['dry-run'])) { $m->rollback(); say('dry run: rolled back'); exit(0); }
        if (file_put_contents($o['journal'], json_encode($J, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE)) === false) throw new RuntimeException('cannot write journal');
        $m->commit();
        say("committed; journal {$o['journal']}");
    } catch (Exception $ex) { $m->rollback(); fail($ex->getMessage()); }
    exit(0);
}

if ($cmd === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true);
    if (!$J || $J['db'] !== $m->db_name) fail('journal is not for ' . $m->db_name);
    $m->begin_transaction();
    try {
        $bad = 0;
        foreach (array_reverse($J['renamed']) as $c) {
            q($m, "UPDATE oc_product SET upc=" . e($m, $c['old_upc']) . " WHERE product_id=" . (int)$c['product_id'] . " AND upc=" . e($m, $c['new_upc']));
            if ($m->affected_rows != 1) { $bad++; say("  CHANGED SINCE: {$c['product_id']} is not '{$c['new_upc']}', left as is"); }
        }
        foreach (array_reverse($J['twins']) as $it) {
            $tid = (int)$it['twin_id'];
            foreach ($it['added_related'] as $ab) q($m, "DELETE FROM oc_product_related WHERE product_id=" . (int)$ab[0] . " AND related_id=" . (int)$ab[1]);
            foreach ($it['added_categories'] as $c) q($m, "DELETE FROM oc_product_to_category WHERE product_id=$tid AND category_id=" . (int)$c);
            foreach ($it['redirect_ids'] as $rid) q($m, "DELETE FROM oc_seo_url_generator_redirects WHERE seo_url_id=" . (int)$rid);
            foreach ($it['seo_rows'] as $s) q($m, "INSERT INTO oc_seo_url SET seo_url_id=" . (int)$s['seo_url_id'] . ", store_id=" . (int)$s['store_id'] . ", language_id=" . (int)$s['language_id'] . ", query=" . e($m, $s['query']) . ", keyword=" . e($m, $s['keyword']));
            q($m, "UPDATE oc_product SET status=" . (int)$it['old_status'] . ", upc=" . e($m, $it['old_upc']) . " WHERE product_id=" . (int)$it['product_id']);
        }
        say('renames restored: ' . (count($J['renamed']) - $bad) . ', not restored: ' . $bad . ', twins restored: ' . count($J['twins']));
        if (isset($o['dry-run'])) { $m->rollback(); say('dry run: rolled back'); exit(0); }
        $m->commit();
        say('rolled back by journal');
    } catch (Exception $ex) { $m->rollback(); fail($ex->getMessage()); }
    exit(0);
}
fail('command: widen | plan | apply | rollback');
