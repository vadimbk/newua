<?php
/**
 * Writes prepared content (descriptions, attributes) of existing Technocom cards (upc EMT-<code>) into the DB.
 *
 * --data JSON: {"<product_id>": {"upc": "EMT-1-0024", "desc": {"2": html, "3": html} | null,
 *               "attrs": [[attribute, ru, uk], ...], "drop": [attribute_id, ...], "name_uk": text}}
 * attribute = id, or "new:<RU name>|<UK name>": found by the name pair in group 8, created there when missing.
 * drop = attributes without a group (never shown on the site) whose value is moved to a visible one.
 * name_uk = new Ukrainian name; the Ukrainian meta title is changed with it when it was the same text.
 * desc null keeps our text. Instead of desc, "fix": {"2" or "3": html} replaces the text of one language only (a text
 * that was in the wrong language); its markup is the one of our own card, so the tag rules of desc are not applied. Attributes are added only where the card does not have that attribute yet, always in both
 * languages. Nothing else on the card changes except date_modified.
 *
 * Commands (/usr/local/lsws/lsphp74/bin/php):
 *   export   --config=<cfg> --out=<json>                     our cards with one EMT code: name, attributes
 *   check    --config=<cfg> --data=<json>                    no DB writes
 *   apply    --config=<cfg> --data=<json> --journal=<file>   one transaction, journal written before COMMIT
 *   rollback --config=<cfg> --journal=<file>                 only where the text is still the one written by apply
 */
require __DIR__ . '/../lib/import_common.php';
require __DIR__ . '/../lib/attr_common.php';

error_reporting(E_ALL);
mysqli_report(MYSQLI_REPORT_OFF);

/** Problems of one description: wrong-language letters, supplier advertising, typographic quotes, unexpected markup. */
function desc_defects($lang, $html) {
    $out = array();
    $t = attr_lang_defect($lang, $html);
    if ($t !== '') $out[] = $t;
    if (preg_match('/cables\.kiev|tcom-group|\+38|\x{260E}|[\x{00AB}\x{00BB}\x{201C}\x{201D}\x{201E}\x{2019}]/u', $html)) $out[] = 'advertising or typographic quotes';
    if (strip_tags($html, '<p><ul><li><b><br>') !== $html) $out[] = 'unexpected tags';
    foreach (array('p', 'ul', 'li', 'b') as $tag)
        if (preg_match_all("/<$tag>/", $html) !== preg_match_all("/<\\/$tag>/", $html)) $out[] = "unbalanced <$tag>";
    return $out;
}

/** Id of the group 8 attribute with this RU+UK name pair; 0 when there is none. */
function find_attr($m, $ru, $uk) {
    static $by = null;
    if ($by === null) {
        $by = array();
        foreach (rows($m, 'SELECT a.attribute_id, r.name ru, u.name uk FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
            JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3 WHERE a.attribute_group_id=' . ATTR_GROUP_ID . ' ORDER BY a.attribute_id DESC') as $x)
            $by[attr_pair_key($x['ru'], $x['uk'])] = (int)$x['attribute_id'];
    }
    $k = attr_pair_key($ru, $uk);
    return isset($by[$k]) ? $by[$k] : 0;
}

/** Check the data file against the DB; returns the work list, stops on any problem. */
function load($m, $file) {
    $data = json_decode((string)file_get_contents($file), true);
    if (!$data) fail("cannot read $file");
    $known = array_column(rows($m, 'SELECT attribute_id FROM oc_attribute_description WHERE language_id IN (2,3) GROUP BY attribute_id HAVING COUNT(*)=2'), 'attribute_id');
    $known = array_flip($known);
    $bad = array(); $work = array();
    foreach ($data as $id => $d) {
        $id = (int)$id;
        $p = rows($m, "SELECT upc FROM oc_product WHERE product_id=$id");
        if (!$p || strcasecmp(trim($p[0]['upc']), $d['upc']) !== 0) { $bad[] = "$id: upc is not {$d['upc']}"; continue; }
        $w = array('upc' => $d['upc'], 'desc' => array(), 'attrs' => array(), 'drop' => array(), 'name' => null);
        if (!empty($d['desc'])) foreach (array(2, 3) as $lang) {
            $new = isset($d['desc'][$lang]) ? trim($d['desc'][$lang]) : '';
            if ($new === '') { $bad[] = "$id: no text for language $lang"; continue; }
            foreach (desc_defects($lang, $new) as $x) $bad[] = "$id lang $lang: $x";
            $old = rows($m, "SELECT description FROM oc_product_description WHERE product_id=$id AND language_id=$lang");
            if (count($old) !== 1) { $bad[] = "$id: no description row for language $lang"; continue; }
            if ($old[0]['description'] !== $new) $w['desc'][$lang] = array('old' => $old[0]['description'], 'new' => $new);
        }
        elseif (!empty($d['fix'])) foreach ($d['fix'] as $lang => $new) {
            $lang = (int)$lang; $new = trim($new);
            if (!in_array($lang, array(2, 3), true) || $new === '') { $bad[] = "$id: bad fix"; continue; }
            if (($t = attr_lang_defect($lang, $new)) !== '') $bad[] = "$id fix: $t";
            if (preg_match('/<(script|iframe|style)\b/i', $new)) $bad[] = "$id fix: script or frame";
            $old = rows($m, "SELECT description FROM oc_product_description WHERE product_id=$id AND language_id=$lang");
            if (count($old) === 1 && $old[0]['description'] !== $new) $w['desc'][$lang] = array('old' => $old[0]['description'], 'new' => $new);
        }
        $has = array_flip(array_column(rows($m, "SELECT DISTINCT attribute_id FROM oc_product_attribute WHERE product_id=$id"), 'attribute_id'));
        $seen = array();
        foreach ($d['attrs'] as $a) {
            list($aid, $ru, $uk) = $a;
            if (preg_match('/^new:([^|]+)\|([^|]+)$/u', (string)$aid, $x)) {
                if ($f = find_attr($m, $x[1], $x[2])) $aid = $f;
                elseif (attr_lang_defect(2, $x[1]) . attr_lang_defect(3, $x[2]) !== '') $bad[] = "wrong language: $aid";
            } elseif (!isset($known[$aid])) $bad[] = "$id: attribute $aid has no RU+UK name";
            if (isset($seen[$aid])) $bad[] = "$id: attribute $aid twice";
            $seen[$aid] = 1;
            if (trim($ru) === '' || trim($uk) === '') $bad[] = "$id: attribute $aid without a value";
            foreach (array(2 => $ru, 3 => $uk) as $lang => $v) if (($t = attr_lang_defect($lang, $v)) !== '') $bad[] = "$id attribute $aid: $t ($v)";
            if (!isset($has[$aid])) $w['attrs'][$aid] = array(2 => oc(trim($ru)), 3 => oc(trim($uk)));
        }
        foreach (isset($d['drop']) ? $d['drop'] : array() as $aid) {
            $aid = (int)$aid;
            $g = rows($m, "SELECT attribute_group_id g FROM oc_attribute WHERE attribute_id=$aid");
            if ($g && (int)$g[0]['g'] !== 0) { $bad[] = "$id: attribute $aid is visible, not dropped"; continue; }
            foreach (rows($m, "SELECT language_id, text FROM oc_product_attribute WHERE product_id=$id AND attribute_id=$aid") as $r) $w['drop'][$aid][$r['language_id']] = $r['text'];
        }
        if (!empty($d['name_uk'])) {
            $n = rows($m, "SELECT name, meta_title FROM oc_product_description WHERE product_id=$id AND language_id=3")[0];
            $new = oc_fit($d['name_uk'], 255);
            if (($t = attr_lang_defect(3, $new)) !== '') $bad[] = "$id name: $t ($new)";
            if ($n['name'] !== $new) $w['name'] = array('old' => $n['name'], 'new' => $new, 'meta_old' => $n['meta_title'], 'meta_new' => same_text($n['meta_title'], $n['name']) ? $new : $n['meta_title']);
        }
        if ($w['desc'] || $w['attrs'] || $w['drop'] || $w['name']) $work[$id] = $w;
    }
    if ($bad) fail(count($bad) . " problems:\n  " . implode("\n  ", array_slice($bad, 0, 40)));
    say(sprintf('names %d, hidden attribute rows moved %d', array_sum(array_map(function ($w) { return $w['name'] ? 1 : 0; }, $work)), array_sum(array_map(function ($w) { return count($w['drop']); }, $work))));
    say(sprintf('cards %d, to change %d: descriptions %d, attributes %d', count($data), count($work),
        array_sum(array_map(function ($w) { return $w['desc'] ? 1 : 0; }, $work)), array_sum(array_map(function ($w) { return count($w['attrs']); }, $work))));
    return $work;
}

function in_transaction($m, $fn) {
    q($m, 'START TRANSACTION');
    try { $fn(); q($m, 'COMMIT'); } catch (Throwable $ex) { $m->query('ROLLBACK'); throw $ex; }
}

$o = opts();
$cmd = $o['_cmd'];
if ($cmd === 'export') {
    $m = db_connect(need($o, 'config'), true);
    $cards = array();
    foreach (rows($m, "SELECT p.product_id, p.upc, r.name, u.name name_uk FROM oc_product p JOIN oc_product_description r ON r.product_id=p.product_id AND r.language_id=2
        JOIN oc_product_description u ON u.product_id=p.product_id AND u.language_id=3 WHERE p.upc LIKE 'EMT-%' ORDER BY p.product_id") as $r)
        if (preg_match('/^EMT-(\d{1,3}-[^,;\s]+)$/u', mb_strtoupper(trim($r['upc'])), $x))
            $cards[$r['product_id']] = array('id' => (int)$r['product_id'], 'upc' => trim($r['upc']), 'code' => $x[1], 'name' => $r['name'], 'name_uk' => $r['name_uk'], 'attrs' => array());
    foreach (array_chunk(array_keys($cards), 1000) as $ids)
        foreach (rows($m, 'SELECT r.product_id, r.attribute_id, a.attribute_group_id g, r.text ru, u.text uk FROM oc_product_attribute r JOIN oc_attribute a USING (attribute_id)
            LEFT JOIN oc_product_attribute u ON u.product_id=r.product_id AND u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.language_id=2 AND r.product_id IN (' . implode(',', $ids) . ')') as $r)
            $cards[$r['product_id']]['attrs'][] = array('id' => (int)$r['attribute_id'], 'group' => (int)$r['g'], 'ru' => oc_plain($r['ru']), 'uk' => oc_plain((string)$r['uk']));
    if (file_put_contents(need($o, 'out'), json_encode(array('db' => $m->db_name, 'cards' => array_values($cards)), JSON_UNESCAPED_UNICODE)) === false) fail('cannot write ' . $o['out']);
    say(count($cards) . ' cards');
} elseif ($cmd === 'check') {
    load(db_connect(need($o, 'config'), true), need($o, 'data'));
} elseif ($cmd === 'apply') {
    $m = db_connect(need($o, 'config'));
    $file = need($o, 'journal');
    if (file_exists($file)) fail("$file exists");
    $work = load($m, need($o, 'data'));
    if (!$work) { say('nothing to do'); exit(0); }
    in_transaction($m, function () use ($m, &$work, $file) {
        $created = array();
        foreach ($work as $id => $w) {           // "new:" attributes get their ids first
            $attrs = array();
            foreach ($w['attrs'] as $aid => $t) {
                if (!is_int($aid)) {
                    if (!isset($created[$aid])) {
                        list($ru, $uk) = explode('|', substr($aid, 4));
                        q($m, 'INSERT INTO oc_attribute SET attribute_group_id=' . ATTR_GROUP_ID . ', sort_order=0');
                        $created[$aid] = (int)$m->insert_id;
                        foreach (array(2 => $ru, 3 => $uk) as $lang => $n) q($m, "INSERT INTO oc_attribute_description SET attribute_id={$created[$aid]}, language_id=$lang, name=" . e($m, oc($n)));
                    }
                    $aid = $created[$aid];
                }
                $attrs[$aid] = $t;
            }
            $work[$id]['attrs'] = $attrs;
        }
        foreach ($work as $id => $w) {
            foreach ($w['desc'] as $lang => $d) {
                q($m, 'UPDATE oc_product_description SET description=' . e($m, $d['new']) . " WHERE product_id=$id AND language_id=$lang");
                if ($m->affected_rows !== 1) throw new RuntimeException("$id lang $lang: description not updated");
            }
            foreach ($w['attrs'] as $aid => $t)
                foreach ($t as $lang => $v) q($m, "INSERT INTO oc_product_attribute SET product_id=$id, attribute_id=" . (int)$aid . ", language_id=$lang, text=" . e($m, $v));
            foreach ($w['drop'] as $aid => $t) q($m, "DELETE FROM oc_product_attribute WHERE product_id=$id AND attribute_id=" . (int)$aid);
            if ($w['name']) {
                q($m, 'UPDATE oc_product_description SET name=' . e($m, $w['name']['new']) . ', meta_title=' . e($m, $w['name']['meta_new']) . " WHERE product_id=$id AND language_id=3 AND BINARY name=" . e($m, $w['name']['old']));
                if ($m->affected_rows !== 1) throw new RuntimeException("$id: name not updated");
            }
            q($m, "UPDATE oc_product SET date_modified=NOW() WHERE product_id=$id");
        }
        foreach ($work as $id => $w) {           // read back inside the transaction
            foreach ($w['desc'] as $lang => $d)
                if (rows($m, "SELECT description FROM oc_product_description WHERE product_id=$id AND language_id=$lang")[0]['description'] !== $d['new']) throw new RuntimeException("$id: text differs after the write");
            foreach ($w['attrs'] as $aid => $t)
                foreach ($t as $lang => $v)
                    if (array_column(rows($m, "SELECT text FROM oc_product_attribute WHERE product_id=$id AND attribute_id=$aid AND language_id=$lang"), 'text') !== array($v)) throw new RuntimeException("$id: attribute $aid differs after the write");
        }
        $j = json_encode(array('db' => $m->db_name, 'time' => date('c'), 'created' => $created, 'items' => $work), JSON_UNESCAPED_UNICODE);
        if ($j === false || file_put_contents($file, $j) === false) throw new RuntimeException("cannot write $file");
    });
    say('written, journal: ' . $file);
} elseif ($cmd === 'rollback') {
    $m = db_connect(need($o, 'config'));
    $j = json_decode((string)file_get_contents(need($o, 'journal')), true);
    if (!$j || $j['db'] !== $m->db_name) fail('journal missing or made for another DB');
    $kept = 0;
    in_transaction($m, function () use ($m, $j, &$kept) {
        foreach ($j['items'] as $id => $w) {
            $id = (int)$id;
            foreach ($w['desc'] as $lang => $d) {
                q($m, 'UPDATE oc_product_description SET description=' . e($m, $d['old']) . " WHERE product_id=$id AND language_id=" . (int)$lang . ' AND BINARY description=' . e($m, $d['new']));
                if ($m->affected_rows !== 1) $kept++;
            }
            foreach ($w['attrs'] as $aid => $t)
                foreach ($t as $lang => $v) {
                    q($m, "DELETE FROM oc_product_attribute WHERE product_id=$id AND attribute_id=" . (int)$aid . ' AND language_id=' . (int)$lang . ' AND BINARY text=' . e($m, $v));
                    if ($m->affected_rows !== 1) $kept++;
                }
            foreach (isset($w['drop']) ? $w['drop'] : array() as $aid => $t)
                foreach ($t as $lang => $v) q($m, "INSERT IGNORE INTO oc_product_attribute SET product_id=$id, attribute_id=" . (int)$aid . ', language_id=' . (int)$lang . ', text=' . e($m, $v));
            if (!empty($w['name'])) {
                q($m, 'UPDATE oc_product_description SET name=' . e($m, $w['name']['old']) . ', meta_title=' . e($m, $w['name']['meta_old']) . " WHERE product_id=$id AND language_id=3 AND BINARY name=" . e($m, $w['name']['new']));
                if ($m->affected_rows !== 1) $kept++;
            }
            q($m, "UPDATE oc_product SET date_modified=NOW() WHERE product_id=$id");
        }
    });
    foreach (isset($j['created']) ? $j['created'] : array() as $aid) {
        $aid = (int)$aid;
        if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE attribute_id=$aid LIMIT 1")) { say("attribute $aid is used by other cards now, kept"); continue; }
        q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$aid");
        q($m, "DELETE FROM oc_attribute WHERE attribute_id=$aid");
    }
    say('restored, left as is because changed since: ' . $kept);
} else fail('usage: export | check | apply | rollback, see the header');
