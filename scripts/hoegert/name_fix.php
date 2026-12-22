<?php
/**
 * Name fixes of HOEGERT cards (name_fix.tsv): a wrong word or size of the name, also in the meta and SEO fields that repeat the name. lsphp74.
 *   name_fix.php fix --config=<config.php> --tsv=<rules> --journal=<before.json> [--dry-run]   (dry run: written and rolled back)
 *   name_fix.php rollback --config=<config.php> --journal=<before.json>
 * The fragment must stand exactly once in the name; texts are compared in the stored (admin) form. One transaction. URLs are not touched.
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
$F = array('name', 'meta_title', 'meta_description', 'meta_keyword', 'tag', 'custom_alt', 'custom_h1', 'custom_h2', 'custom_imgtitle', 'custom_title');
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J as $r) { $set = array(); foreach ($F as $f) $set[] = "$f=" . e($m, $r[$f]); q($m, 'UPDATE oc_product_description SET ' . implode(', ', $set) . ' WHERE product_id=' . (int)$r['product_id'] . ' AND language_id=' . (int)$r['language_id']); }
    q($m, 'COMMIT'); say(count($J) . ' rows rolled back'); exit;
}
if ($o['_cmd'] !== 'fix') fail('fix | rollback');
$R = array();
foreach (file(need($o, 'tsv'), FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) { if ($l[0] === '#') continue; $x = explode("\t", $l); if (count($x) !== 4) fail("bad line: $l"); $R[(int)$x[0] . '/' . (int)$x[1]][] = array(oc($x[2]), oc($x[3])); }
q($m, 'START TRANSACTION'); $before = array(); $n = 0;
try {
    foreach ($R as $k => $rules) {
        list($pid, $lang) = explode('/', $k); $row = rows($m, 'SELECT product_id, language_id, ' . implode(', ', $F) . " FROM oc_product_description WHERE product_id=$pid AND language_id=$lang");
        if (!$row) throw new RuntimeException("$k: no row"); $row = $row[0]; $before[] = $row; $new = $row;
        foreach ($rules as $r) {
            if (substr_count($row['name'], $r[0]) !== 1) throw new RuntimeException("$k: '" . $r[0] . "' is not once in the name: " . $row['name']);
            foreach ($F as $f) $new[$f] = str_replace($r[0], $r[1], $new[$f]);
        }
        $set = array(); foreach ($F as $f) if ($new[$f] !== $row[$f]) $set[] = "$f=" . e($m, $new[$f]);
        say("$k: " . oc_plain($row['name']) . '  ->  ' . oc_plain($new['name']) . '  (' . count($set) . ' fields)');
        if ($set) { q($m, 'UPDATE oc_product_description SET ' . implode(', ', $set) . " WHERE product_id=$pid AND language_id=$lang"); $n++; }
    }
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say("dry run: $n rows would change"); exit; }
    $jf = need($o, 'journal'); if (!file_put_contents($jf, json_encode($before, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    q($m, 'COMMIT'); say("$n rows changed, journal $jf");
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
