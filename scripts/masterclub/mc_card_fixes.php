<?php
/**
 * Text and attribute fixes for imported Masterclub cards (upc MC<code>), driven by a JSON fix list.
 * Owner approved 2026-12-20 (list in save/masterclub/import/fixes_20261220.json).
 *
 * Fix list keys:
 *   text:        [{code, field: description_ru|description_uk, from, to}]  plain-text replace, exactly one occurrence.
 *   attr_remove: [{code, name_ru}]                                       drop that attribute from the card.
 *   attr_rename: [{code, from_ru, to_ru, to_uk}]                         move the card's value to the attribute
 *                                                                         whose ru+uk names match exactly.
 *
 * Commands (lsphp74):
 *   content     --content=<dir> --fixes=<json> [--dry-run]       edit the content json files (backup .bak_<ts>)
 *   db          --config=<cfg> --fixes=<json> --journal=<json> [--dry-run]   same fixes on the imported cards
 *   attr-names  --config=<cfg> --journal=<json> [--dry-run]      attribute names with a backtick instead of
 *                                                                 the apostrophe ("Ob `em") -> straight apostrophe
 *   rollback    --config=<cfg> --journal=<json> [--dry-run]      undo db or attr-names by its journal
 */
require __DIR__ . '/../lib/import_common.php';

error_reporting(E_ALL);
mb_internal_encoding('UTF-8');
const LANGS = array('ru' => 2, 'uk' => 3);

$o = opts();
$cmd = $o['_cmd'];
$dry = isset($o['dry-run']);

function load_fixes($o) {
    $f = json_decode((string)file_get_contents(need($o, 'fixes')), true);
    if (!is_array($f)) fail('fixes json invalid');
    foreach (array('text', 'attr_remove', 'attr_rename') as $k) if (!isset($f[$k])) $f[$k] = array();
    return $f;
}
function count_one($hay, $needle, $what) {
    $n = substr_count($hay, $needle);
    if ($n !== 1) throw new RuntimeException("$what: '$needle' found $n times, need 1");
}

/** Attribute id whose ru and uk names are exactly these (stored form oc()). */
function attr_by_pair($m, $ru, $uk) {
    $r = rows($m, "SELECT a.attribute_id, (SELECT COUNT(*) FROM oc_product_attribute pa WHERE pa.attribute_id=a.attribute_id) uses
        FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
        JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3
        WHERE r.name=" . e($m, oc($ru)) . " AND u.name=" . e($m, oc($uk)) . " ORDER BY uses DESC, a.attribute_id");
    if (!$r) throw new RuntimeException("attribute '$ru' / '$uk' not found");
    return (int)$r[0]['attribute_id'];
}
function product_by_code($m, $code) {
    $r = rows($m, "SELECT product_id FROM oc_product WHERE upc=" . e($m, 'MC' . $code));
    if (count($r) !== 1) throw new RuntimeException("MC$code: " . count($r) . ' cards');
    return (int)$r[0]['product_id'];
}

try {
    if ($cmd === 'content') {
        $dir = rtrim(need($o, 'content'), '/');
        $F = load_fixes($o);
        $files = array();
        $get = function ($code) use (&$files, $dir) {
            if (!isset($files[$code])) {
                $c = json_decode((string)@file_get_contents("$dir/$code.json"), true);
                if (!$c) throw new RuntimeException("$dir/$code.json missing or invalid");
                $files[$code] = $c;
            }
            return $files[$code];
        };
        foreach ($F['text'] as $t) {
            $c = $get($t['code']);
            count_one($c[$t['field']], $t['from'], "{$t['code']} {$t['field']}");
            $files[$t['code']][$t['field']] = str_replace($t['from'], $t['to'], $c[$t['field']]);
        }
        foreach ($F['attr_remove'] as $a) {
            $c = $get($a['code']); $keep = array(); $n = 0;
            foreach ($c['attributes'] as $at) { if ($at['name_ru'] === $a['name_ru']) $n++; else $keep[] = $at; }
            if ($n !== 1) throw new RuntimeException("{$a['code']}: attribute '{$a['name_ru']}' found $n times");
            $files[$a['code']]['attributes'] = $keep;
        }
        foreach ($F['attr_rename'] as $a) {
            $c = $get($a['code']); $n = 0;
            foreach ($c['attributes'] as $i => $at) if ($at['name_ru'] === $a['from_ru']) {
                $n++; $files[$a['code']]['attributes'][$i]['name_ru'] = $a['to_ru']; $files[$a['code']]['attributes'][$i]['name_uk'] = $a['to_uk'];
            }
            if ($n !== 1) throw new RuntimeException("{$a['code']}: attribute '{$a['from_ru']}' found $n times");
        }
        $ts = date('YmdHis');
        foreach ($files as $code => $c) {
            say("$code.json changed" . ($dry ? ' (dry run)' : ''));
            if ($dry) continue;
            if (!copy("$dir/$code.json", "$dir/$code.json.bak_$ts")) fail("backup $code.json");
            file_put_contents("$dir/$code.json", json_encode($c, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . "\n");
        }
        exit(0);
    }

    $m = db_connect(need($o, 'config'));
    $jfile = need($o, 'journal');
    if ($cmd !== 'rollback' && !$dry && file_exists($jfile)) fail("journal $jfile already exists");
    say('DB=' . $m->db_name . ($dry ? ' (dry run)' : ''));
    q($m, 'START TRANSACTION');

    if ($cmd === 'db') {
        $F = load_fixes($o);
        $J = array('kind' => 'db', 'db' => $m->db_name, 'made' => date('c'), 'desc' => array(), 'attr_rows' => array());
        $desc = array(); // pid|lang => plain text
        foreach ($F['text'] as $t) {
            $pid = product_by_code($m, $t['code']);
            $lang = LANGS[substr($t['field'], -2)];
            $k = "$pid|$lang";
            if (!isset($desc[$k])) {
                $raw = rows($m, "SELECT description FROM oc_product_description WHERE product_id=$pid AND language_id=$lang")[0]['description'];
                $J['desc'][$k] = $raw;
                $plain = oc_plain($raw);
                if (htmlspecialchars($plain, ENT_COMPAT, 'UTF-8') !== $raw) throw new RuntimeException("MC{$t['code']} lang $lang: stored form is not htmlspecialchars(plain)");
                $desc[$k] = $plain;
            }
            count_one($desc[$k], $t['from'], "MC{$t['code']} {$t['field']}");
            $desc[$k] = str_replace($t['from'], $t['to'], $desc[$k]);
        }
        foreach ($desc as $k => $plain) {
            list($pid, $lang) = explode('|', $k);
            q($m, "UPDATE oc_product_description SET description=" . e($m, htmlspecialchars($plain, ENT_COMPAT, 'UTF-8')) . " WHERE product_id=$pid AND language_id=$lang");
        }
        $card_attr = function ($pid, $ru) use ($m) {
            $r = rows($m, "SELECT pa.attribute_id FROM oc_product_attribute pa JOIN oc_attribute_description d ON d.attribute_id=pa.attribute_id AND d.language_id=2
                WHERE pa.product_id=$pid AND pa.language_id=2 AND d.name=" . e($m, oc($ru)));
            if (count($r) !== 1) throw new RuntimeException("product $pid: attribute '$ru' found " . count($r) . ' times');
            return (int)$r[0]['attribute_id'];
        };
        foreach ($F['attr_remove'] as $a) {
            $pid = product_by_code($m, $a['code']);
            $aid = $card_attr($pid, $a['name_ru']);
            foreach (rows($m, "SELECT * FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid") as $r) $J['attr_rows'][] = $r;
            q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid");
            say("MC{$a['code']}: attribute $aid removed");
        }
        foreach ($F['attr_rename'] as $a) {
            $pid = product_by_code($m, $a['code']);
            $from = $card_attr($pid, $a['from_ru']);
            $to = attr_by_pair($m, $a['to_ru'], $a['to_uk']);
            if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$to")) throw new RuntimeException("product $pid already has attribute $to");
            foreach (rows($m, "SELECT * FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$from") as $r) $J['attr_rows'][] = $r;
            $J['moved'][] = array('product_id' => $pid, 'from' => $from, 'to' => $to);
            q($m, "UPDATE oc_product_attribute SET attribute_id=$to WHERE product_id=$pid AND attribute_id=$from");
            say("MC{$a['code']}: attribute $from -> $to");
        }
        say('descriptions changed: ' . count($desc));
    } elseif ($cmd === 'attr-names') {
        $J = array('kind' => 'attr-names', 'db' => $m->db_name, 'made' => date('c'), 'names' => array());
        foreach (rows($m, "SELECT attribute_id, language_id, name FROM oc_attribute_description WHERE name LIKE '%`%'") as $r) {
            $new = preg_replace('/\s*`\s*/u', "'", $r['name']);
            $J['names'][] = $r;
            q($m, "UPDATE oc_attribute_description SET name=" . e($m, $new) . " WHERE attribute_id=" . (int)$r['attribute_id'] . " AND language_id=" . (int)$r['language_id']);
            say("attribute {$r['attribute_id']} lang {$r['language_id']}: {$r['name']} -> $new");
        }
    } elseif ($cmd === 'rollback') {
        $J = json_decode((string)file_get_contents($jfile), true);
        if (!$J || $J['db'] !== $m->db_name) fail('journal missing or for another DB');
        if ($J['kind'] === 'db') {
            foreach ($J['desc'] as $k => $raw) {
                list($pid, $lang) = explode('|', $k);
                q($m, "UPDATE oc_product_description SET description=" . e($m, $raw) . " WHERE product_id=" . (int)$pid . " AND language_id=" . (int)$lang);
            }
            foreach (isset($J['moved']) ? $J['moved'] : array() as $mv)
                q($m, "DELETE FROM oc_product_attribute WHERE product_id=" . (int)$mv['product_id'] . " AND attribute_id=" . (int)$mv['to']);
            foreach ($J['attr_rows'] as $r)
                q($m, "REPLACE INTO oc_product_attribute SET product_id=" . (int)$r['product_id'] . ", attribute_id=" . (int)$r['attribute_id']
                    . ", language_id=" . (int)$r['language_id'] . ", text=" . e($m, $r['text']));
        } else {
            foreach ($J['names'] as $r)
                q($m, "UPDATE oc_attribute_description SET name=" . e($m, $r['name']) . " WHERE attribute_id=" . (int)$r['attribute_id'] . " AND language_id=" . (int)$r['language_id']);
        }
        say('rolled back by journal');
    } else throw new RuntimeException('usage: content|db|attr-names|rollback');

    if ($dry) { q($m, 'ROLLBACK'); say('dry run, rolled back'); exit(0); }
    if ($cmd !== 'rollback') file_put_contents($jfile, json_encode($J, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE));
    q($m, 'COMMIT');
    say('committed' . ($cmd !== 'rollback' ? "; journal $jfile" : ''));
} catch (Exception $ex) {
    if (isset($m)) q($m, 'ROLLBACK');
    fail($ex->getMessage());
}
