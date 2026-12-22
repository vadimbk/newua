<?php
/**
 * Small language fixes by a JSON spec (spec.json next to this file). lsphp74.
 *   fix.php fix      --config=<config.php> --spec=<spec.json> --journal=<file.json> [--dry-run]
 *   fix.php rollback --config=<config.php> --journal=<file.json>
 * desc_rows: a missing oc_product_description row (other columns from the card's row in another language); description copied from another card's row (description_from: [pid, lang]),
 *            optional SEO keyword (must be free). The row must not exist yet.
 * attr_text: oc_product_attribute text of one card, attribute and language; the stored text must equal "old" (plain form).
 * One transaction; the journal holds what is needed to undo.
 */
require_once __DIR__ . '/../lib/import_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J['desc_rows'] as $r) {
        q($m, 'DELETE FROM oc_product_description WHERE product_id=' . (int)$r['product_id'] . ' AND language_id=' . (int)$r['language_id']);
        if ($r['seo_url_id']) q($m, 'DELETE FROM oc_seo_url WHERE seo_url_id=' . (int)$r['seo_url_id']);
    }
    foreach ($J['attr_text'] as $r) q($m, 'UPDATE oc_product_attribute SET text=' . e($m, $r['text']) . ' WHERE product_id=' . (int)$r['product_id'] . ' AND attribute_id=' . (int)$r['attribute_id'] . ' AND language_id=' . (int)$r['language_id']);
    q($m, 'COMMIT'); say('rolled back'); exit;
}
if ($o['_cmd'] !== 'fix') fail('fix | rollback');
$S = json_decode(file_get_contents(need($o, 'spec')), true); if (!$S) fail('bad spec');
$J = array('desc_rows' => array(), 'attr_text' => array()); q($m, 'START TRANSACTION');
try {
    foreach ($S['desc_rows'] as $r) {
        $pid = (int)$r['product_id']; $l = (int)$r['language_id'];
        if (rows($m, "SELECT 1 FROM oc_product_description WHERE product_id=$pid AND language_id=$l")) throw new RuntimeException("$pid/$l: row exists");
        list($fp, $fl) = array_map('intval', $r['description_from']);
        $d = rows($m, "SELECT description FROM oc_product_description WHERE product_id=$fp AND language_id=$fl"); if (!$d) throw new RuntimeException("$fp/$fl: no source row");
        $base = rows($m, "SELECT * FROM oc_product_description WHERE product_id=$pid AND language_id<>$l LIMIT 1"); if (!$base) throw new RuntimeException("$pid: no other language row");
        $row = array_merge($base[0], array('product_id' => $pid, 'language_id' => $l, 'name' => oc($r['name']), 'description' => $d[0]['description'], 'tag' => oc($r['tag']),
                     'meta_title' => oc($r['meta_title']), 'meta_description' => oc($r['meta_description']), 'meta_keyword' => ''));   // other columns from the card's own row
        $c = array(); $v = array(); foreach ($row as $k => $x) { $c[] = "`$k`"; $v[] = e($m, $x); }
        q($m, 'INSERT INTO oc_product_description (' . implode(', ', $c) . ') VALUES (' . implode(', ', $v) . ')');
        $sid = 0;
        if (!empty($r['keyword'])) {
            if (rows($m, 'SELECT 1 FROM oc_seo_url WHERE keyword=' . e($m, $r['keyword']))) throw new RuntimeException("$pid: keyword taken");
            if (rows($m, "SELECT 1 FROM oc_seo_url WHERE query='product_id=$pid' AND language_id=$l")) throw new RuntimeException("$pid/$l: has a keyword");
            q($m, "INSERT INTO oc_seo_url (store_id, language_id, query, keyword) VALUES (0, $l, 'product_id=$pid', " . e($m, $r['keyword']) . ')'); $sid = (int)$m->insert_id;
        }
        $J['desc_rows'][] = array('product_id' => $pid, 'language_id' => $l, 'seo_url_id' => $sid); say("$pid/$l: row added, keyword " . ($r['keyword'] ?? '-'));
    }
    foreach ($S['attr_text'] as $r) {
        $w = 'product_id=' . (int)$r['product_id'] . ' AND attribute_id=' . (int)$r['attribute_id'] . ' AND language_id=' . (int)$r['language_id'];
        $t = rows($m, "SELECT text FROM oc_product_attribute WHERE $w"); if (count($t) !== 1) throw new RuntimeException("$w: no row");
        if (oc_plain($t[0]['text']) !== $r['old']) throw new RuntimeException("$w: stored text differs: " . $t[0]['text']);
        q($m, 'UPDATE oc_product_attribute SET text=' . e($m, oc($r['new'])) . " WHERE $w");
        $J['attr_text'][] = array('product_id' => (int)$r['product_id'], 'attribute_id' => (int)$r['attribute_id'], 'language_id' => (int)$r['language_id'], 'text' => $t[0]['text']);
        say("$w: " . $r['new']);
    }
    if (isset($o['dry-run'])) { q($m, 'ROLLBACK'); say('dry run, rolled back'); exit; }
    $jf = need($o, 'journal'); if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    q($m, 'COMMIT'); say("done, journal $jf");
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
