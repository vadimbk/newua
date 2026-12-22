<?php
/**
 * One-off rename of attribute names by exact old text (attr_name_fix.tsv: attribute_id, language_id, old name, new name). lsphp74.
 *   attr_name_fix.php fix --config=<config.php> --tsv=<rules> --journal=<file.json>   |   rollback --config=<config.php> --journal=<file.json>
 * A row whose stored name is not the old text stops the run. The pair must not collide with another attribute (attr_pair_key).
 */
require_once __DIR__ . '/../lib/attr_common.php';
$o = opts(); $m = db_connect(need($o, 'config'));
if ($o['_cmd'] === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal'); q($m, 'START TRANSACTION');
    foreach ($J as $r) q($m, 'UPDATE oc_attribute_description SET name=' . e($m, $r['old']) . ' WHERE attribute_id=' . (int)$r['id'] . ' AND language_id=' . (int)$r['lang']);
    q($m, 'COMMIT'); say(count($J) . ' names rolled back'); exit;
}
if ($o['_cmd'] !== 'fix') fail('fix | rollback');
q($m, 'START TRANSACTION'); $J = array();
try {
    foreach (file(need($o, 'tsv'), FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) {
        if ($l[0] === '#') continue; $x = explode("\t", $l); if (count($x) !== 4) throw new RuntimeException("bad line: $l");
        list($id, $lang) = array((int)$x[0], (int)$x[1]);
        $r = rows($m, "SELECT name FROM oc_attribute_description WHERE attribute_id=$id AND language_id=$lang");
        if (!$r || $r[0]['name'] !== oc($x[2])) throw new RuntimeException("$id/$lang: stored name is not the old text");
        q($m, 'UPDATE oc_attribute_description SET name=' . e($m, oc($x[3])) . " WHERE attribute_id=$id AND language_id=$lang");
        $p = rows($m, "SELECT r.name ru, u.name uk FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.attribute_id=$id AND r.language_id=2")[0];
        $k = attr_pair_key(oc_plain($p['ru']), oc_plain($p['uk']));
        foreach (rows($m, "SELECT r.attribute_id id, r.name ru, u.name uk FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.language_id=2 AND r.attribute_id<>$id") as $q)
            if (attr_pair_key(oc_plain($q['ru']), oc_plain($q['uk'])) === $k) throw new RuntimeException("$id: the new pair equals attribute " . $q['id']);
        $J[] = array('id' => $id, 'lang' => $lang, 'old' => $r[0]['name']); say("$id/$lang: " . $x[2] . ' -> ' . $x[3]);
    }
    $jf = need($o, 'journal'); if (!file_put_contents($jf, json_encode($J, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    q($m, 'COMMIT'); say(count($J) . " names changed, journal $jf");
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
