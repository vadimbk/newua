<?php
/**
 * Attribute rules shared by the supplier imports (intertool_import_new.php, hoegert_import_new.php) and the Intertool
 * attribute rebuild (blog_audit_w2/cards/intertool/rebuild_int.php). Require it, never run it. lsphp74.
 *
 * Rules come from the 2026-12-19 attribute cleanup on ls and prod (blog audit "tails", cards/attrs_other):
 * - an attribute is one RU+UK name pair in group 8; names compared without case, spaces and punctuation;
 * - a card row is written in BOTH languages or not at all (one-language halves were 3058 split pairs on HOEGERT cards);
 * - values: entities decoded, <br> turned into "; " (an admin save would escape it into visible text), tags stripped;
 * - names and texts stored the admin way through oc() (see import_common.php);
 * - known wrong-language supplier texts fixed from scripts/attr_text_fix.tsv (lang, old, new; checked through AI Studio);
 * - RU text with Ukrainian-only letters, UK text with Russian-only letters is a defect to fix, not to import.
 */
require_once __DIR__ . '/import_common.php';

define('ATTR_LANG_RU', 2);
define('ATTR_LANG_UK', 3);
define('ATTR_GROUP_ID', 8);
define('ATTR_TEXT_FIX_TSV', dirname(__DIR__) . '/attr_text_fix.tsv');
define('ATTR_NAME_ALIAS_TSV', dirname(__DIR__) . '/attr_name_alias.tsv');
// UK machine-translation fixes of attribute values (uk_mt_cleanup session, 2026-12-19): old TAB new TAB ru-condition
define('ATTR_UK_MT_TSV', dirname(__DIR__) . '/uk_mt_cleanup/final_attr_prod.tsv');

// Intertool feed defects seen 2026-12-19: UA name missing for some params, Latin lookalike letters in RU names.
const ATTR_INT_UA_NAME = array('Тип спирали' => 'Тип спіралі', 'Сила тока' => 'Сила струму', 'Максимальная ширина захвата' => 'Максимальна ширина захоплення');
const ATTR_INT_FIX_RU = array('Мaксимальная' => 'Максимальная', 'Цeна' => 'Цена');

/** Name key: decoded, lower case, without spaces and punctuation (the key the 2026-12-19 rebuild matched pairs by). */
function attr_key($s) {
    return preg_replace('/[\s,.:;\'"`()\/-]+/u', '', mb_strtolower(html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8')));
}

/** Looser key for the last-resort name match: also superscripts and Latin lookalikes folded (м² = м2, A·ч = А·ч). */
function attr_loose_key($s) {
    return strtr(attr_key($s), array('²' => '2', '³' => '3', '·' => '', 'a' => 'а', 'e' => 'е', 'o' => 'о', 'p' => 'р', 'c' => 'с',
        'x' => 'х', 'y' => 'у', 'k' => 'к', 'm' => 'м', 't' => 'т', 'b' => 'в', 'h' => 'н', 'i' => 'і'));
}

/** Key of an RU+UK name pair: RU by attr_key, UK by attr_loose_key (the supplier writes "Твердiсть" with a Latin i;
 *  the 2026-12-19 duplicate merge grouped attributes the same way). */
function attr_pair_key($ru, $uk) { return attr_key($ru) . '|' . attr_loose_key($uk); }

/** Attribute id for "Частота": the mains frequency (50 / 60 Hz) of a tool goes to the group "Характеристики", not to "Измерения"
 *  (Vadym 2026-12-21, YT-82223). Measuring devices, lamps, kettles, pumps and so on keep $id. */
function attr_mains_id($m, $pid, $name_ru, $text_ru, $id) {
    static $to = null, $tools = null;
    if (attr_key($name_ru) !== 'частота' || !preg_match('/^(50|60|50[-\/]60) ?Гц$/u', trim($text_ru))) return $id;
    if ($to === null) {
        $r = rows($m, "SELECT a.attribute_id id FROM oc_attribute a JOIN oc_attribute_description d ON d.attribute_id=a.attribute_id AND d.language_id=" . ATTR_LANG_RU . " WHERE a.attribute_group_id=" . ATTR_GROUP_ID . " AND d.name='Частота' ORDER BY id LIMIT 1");
        $to = $r ? (int)$r[0]['id'] : 0;
        // the section "Инструменты", soldering irons and stations, heat guns, powered garden tools, plastic welders, sandblasting
        $c = rows($m, "SELECT d.category_id id FROM oc_category_description d JOIN oc_category k ON k.category_id=d.category_id AND k.parent_id=0 WHERE d.language_id=" . ATTR_LANG_RU . " AND d.name='Инструменты'");
        $tools = implode(',', array_merge(array_map('intval', array_column($c, 'id')), array(602, 102, 100, 101, 362, 193, 739, 453, 313, 336, 330, 314)));
    }
    if (!$to) return $id;
    return rows($m, "SELECT 1 x FROM oc_product_to_category pc JOIN oc_category_path cp ON cp.category_id=pc.category_id WHERE pc.product_id=" . (int)$pid . " AND cp.path_id IN ($tools) LIMIT 1") ? $to : $id;
}

/** Attribute value as plain text: entities decoded, <br> -> "; ", tags stripped, spaces collapsed. */
function attr_clean_value($s) {
    $s = html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8');
    $s = preg_replace('/\s*<br\s*\/?>\s*/i', "\x01", $s);
    $s = preg_replace('/([;,])\x01/u', '$1 ', $s);
    $s = str_replace("\x01", '; ', $s);
    // a bare comparison sign ("< 300 мкВ", "<0,25 Ом") is text, not a tag: strip_tags would drop the rest of the value
    $s = preg_replace('/<(?![a-zA-Z\/!])/u', "\x02", $s);
    $s = str_replace("\x02", '<', strip_tags($s));
    $s = preg_replace('/\s+/u', ' ', $s);
    return trim($s, " ;,");
}

/** Attribute name as plain text: spaces collapsed, no trailing comma/colon/semicolon (367 names fixed 2026-12-19). */
function attr_clean_name($s) {
    $s = preg_replace('/\s+/u', ' ', html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8'));
    // Latin lookalike letters inside a Cyrillic word ("A·ч", "Мaксимальная") become Cyrillic
    $s = preg_replace_callback('/[^\s,;:()\/]+/u', function ($m) {
        if (!preg_match('/\p{Cyrillic}/u', $m[0])) return $m[0];
        return strtr($m[0], array('A' => 'А', 'a' => 'а', 'B' => 'В', 'C' => 'С', 'c' => 'с', 'E' => 'Е', 'e' => 'е', 'H' => 'Н', 'K' => 'К',
            'M' => 'М', 'O' => 'О', 'o' => 'о', 'P' => 'Р', 'p' => 'р', 'T' => 'Т', 'X' => 'Х', 'x' => 'х', 'y' => 'у'));
    }, $s);
    return trim(rtrim(trim($s), ',:;'));
}

/** Known wrong-language text of language $lang replaced by its checked translation (exact match). */
function attr_text_fix($lang, $s) {
    static $M = null;
    if ($M === null) {
        $M = array();
        if (!is_file(ATTR_TEXT_FIX_TSV)) fail('missing ' . ATTR_TEXT_FIX_TSV);
        foreach (array_slice(file(ATTR_TEXT_FIX_TSV, FILE_IGNORE_NEW_LINES), 1) as $x) {
            $c = explode("\t", $x);
            if (count($c) === 3) $M[(int)$c[0]][$c[1]] = $c[2];
        }
    }
    return isset($M[$lang][$s]) ? $M[$lang][$s] : $s;
}

/** UK value after the reviewed machine-translation fixes (ATTR_UK_MT_TSV): exact match, and the RU text must equal the
 *  fix's RU condition when it has one ("6 г" -> "6 год" only where RU says "6 ч"). */
function attr_uk_mt_fix($uk, $ru) {
    static $M = null;
    if ($M === null) {
        $M = array();
        if (is_file(ATTR_UK_MT_TSV))
            foreach (array_slice(file(ATTR_UK_MT_TSV, FILE_IGNORE_NEW_LINES), 1) as $x) {
                $c = explode("\t", $x);
                if (count($c) >= 2 && $c[0] !== $c[1]) $M[$c[0]] = array($c[1], isset($c[2]) ? $c[2] : '');
            }
    }
    $k = trim($uk);
    if (!isset($M[$k])) return $uk;
    return ($M[$k][1] === '' || trim($M[$k][1]) === trim($ru)) ? $M[$k][0] : $uk;
}

/** Supplier spelling of an attribute name -> the UK name of the existing attribute (scripts/attr_name_alias.tsv, typos fixed in the DB). */
function attr_name_alias($uk) {
    static $M = null;
    if ($M === null) {
        $M = array();
        if (is_file(ATTR_NAME_ALIAS_TSV))
            foreach (array_slice(file(ATTR_NAME_ALIAS_TSV, FILE_IGNORE_NEW_LINES), 1) as $x) {
                $c = explode("\t", $x);
                if (count($c) >= 2 && $c[0] !== '') $M[attr_key($c[0])] = $c[1];
            }
    }
    $k = attr_key($uk);
    return isset($M[$k]) ? $M[$k] : $uk;
}

/** '' or why the text does not belong to the language: Ukrainian-only letters in RU, Russian-only letters in UK. */
function attr_lang_defect($lang, $s) {
    $s = html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8');
    if ($lang == ATTR_LANG_RU && preg_match('/[іїєґІЇЄҐ]/u', $s)) return 'Ukrainian letters in RU text';
    if ($lang == ATTR_LANG_UK && preg_match('/[ыэъёЫЭЪЁ]/u', $s)) return 'Russian letters in UK text';
    return '';
}

/**
 * Intertool: RU and UA param lists of one offer -> attribute targets, paired by position (the feed's own convention).
 * $ru, $ua: lists of array(name, unit, value). Returns list of array('name_ru', 'name_uk', 'text_ru', 'text_uk', 'key'),
 * first occurrence of a name pair wins; null when the lists differ in length. $skipped counts dropped params.
 */
function attr_int_targets($ru, $ua, &$skipped) {
    if (count($ru) !== count($ua)) return null;
    $full = function ($p) { return trim($p[0]) . (trim($p[1]) !== '' ? ', ' . mb_strtolower(trim($p[1])) : ''); };
    $out = array(); $seen = array();
    foreach ($ru as $i => $r) {
        $u = $ua[$i];
        if (trim($r[2]) === '' && trim($u[2]) === '') continue;
        $r[0] = strtr(trim($r[0]), ATTR_INT_FIX_RU); $u[0] = trim($u[0]);
        if ($u[0] === '' && isset(ATTR_INT_UA_NAME[$r[0]])) $u[0] = ATTR_INT_UA_NAME[$r[0]];
        if ($r[0] === '' || $u[0] === '' || in_array(mb_strtolower($r[0]), array('цена', 'ціна'), true)) { $skipped++; continue; }
        $n_ru = $full($r); $n_uk = $full($u);
        $k = attr_pair_key($n_ru, $n_uk);
        if (isset($seen[$k])) continue;
        $seen[$k] = true;
        $out[] = array('name_ru' => $n_ru, 'name_uk' => $n_uk, 'key' => $k,
            'text_ru' => attr_text_fix(ATTR_LANG_RU, attr_clean_value($r[2])), 'text_uk' => attr_text_fix(ATTR_LANG_UK, attr_clean_value($u[2])));
        $out[count($out) - 1]['text_uk'] = attr_uk_mt_fix($out[count($out) - 1]['text_uk'], $out[count($out) - 1]['text_ru']);
    }
    return $out;
}

/**
 * Group-8 attributes of a DB: ids per name-pair key, per UK key, per RU key and per loose UK key. Within each list the
 * preferred attribute comes first: both names set, RU name without Ukrainian letters, most used, lowest id.
 */
function attr_index($m) {
    $all = array();
    foreach (rows($m, "SELECT a.attribute_id id, r.name ru, u.name uk, COALESCE(c.n, 0) used
                       FROM oc_attribute a
                       LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=a.attribute_id
                       LEFT JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=" . ATTR_LANG_RU . "
                       LEFT JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=" . ATTR_LANG_UK . "
                       WHERE a.attribute_group_id=" . ATTR_GROUP_ID) as $r) {
        $ru = attr_clean_name($r['ru']); $uk = attr_clean_name($r['uk']);
        $good = ($ru !== '' && $uk !== '' ? 2 : 0) + (attr_lang_defect(ATTR_LANG_RU, $ru) === '' ? 1 : 0);
        // keys from the stored names (as rebuild_int.php matched them), display names cleaned
        $all[] = array('id' => (int)$r['id'], 'ru' => $ru, 'uk' => $uk, 'kr' => attr_key($r['ru']), 'ku' => attr_key($r['uk']), 'kl' => attr_loose_key($r['uk']), 'used' => (int)$r['used'], 'good' => $good);
    }
    usort($all, function ($a, $b) { return array($b['good'], $b['used'], $a['id']) <=> array($a['good'], $a['used'], $b['id']); });
    $idx = array('pair' => array(), 'uk' => array(), 'ru' => array(), 'loose' => array(), 'names' => array());
    foreach ($all as $a) {
        $idx['names'][$a['id']] = array('ru' => $a['ru'], 'uk' => $a['uk']);
        if ($a['kr'] !== '' && $a['ku'] !== '') $idx['pair'][$a['kr'] . '|' . $a['kl']][] = $a['id'];
        if ($a['ku'] !== '') { $idx['uk'][$a['ku']][] = $a['id']; $idx['loose'][attr_loose_key($a['uk'])][] = $a['id']; }
        if ($a['kr'] !== '') $idx['ru'][$a['kr']][] = $a['id'];
    }
    return $idx;
}

/**
 * Existing attribute for a name pair, 0 when none. $loose = false: exact pair only (Intertool, both names come from the
 * supplier). $loose = true (HOEGERT, RU name may be missing or come from another page): pair, then UK name, then RU
 * name, then the loose UK key. $how says which step matched.
 */
function attr_find($idx, $name_ru, $name_uk, $loose, &$how) {
    $how = '';
    $kr = attr_key($name_ru); $ku = attr_key($name_uk); $kp = attr_pair_key($name_ru, $name_uk);
    if ($kr !== '' && $ku !== '' && isset($idx['pair'][$kp])) { $how = 'pair'; return $idx['pair'][$kp][0]; }
    if (!$loose) return 0;
    if ($ku !== '' && isset($idx['uk'][$ku])) { $how = 'uk name'; return $idx['uk'][$ku][0]; }
    if ($kr !== '' && isset($idx['ru'][$kr])) { $how = 'ru name'; return $idx['ru'][$kr][0]; }
    $kl = attr_loose_key($name_uk);
    if ($kl !== '' && isset($idx['loose'][$kl])) { $how = 'loose uk name'; return $idx['loose'][$kl][0]; }
    return 0;
}

/** Defects of one target row (both texts are plain text): '' when it may be written. */
function attr_row_defect($a) {
    if ($a['name_ru'] === '' || $a['name_uk'] === '') return 'name missing in one language';
    if ($a['text_ru'] === '' || $a['text_uk'] === '') return 'text missing in one language';
    foreach (array(ATTR_LANG_RU => 'ru', ATTR_LANG_UK => 'uk') as $l => $k) {
        if ($why = attr_lang_defect($l, $a["name_$k"])) return "name: $why";
        if ($why = attr_lang_defect($l, $a["text_$k"])) return "text: $why";
    }
    if (preg_match('/<|>/', $a['text_ru'] . $a['text_uk'])) return 'markup in text';
    return '';
}

/** Group "Дополнительные характеристики": rare parameters of a card as a block of their own under "Характеристики"
 *  (Vadym 2026-12-22: one row per parameter, not one attribute holding a list). Found by its RU name; created when missing
 *  unless $create is false (read-only plan), then 0. */
define('ATTR_EXT_GROUP', array('Дополнительные характеристики', 'Додаткові характеристики'));
function attr_group_ext($m, $create = true) {
    $r = rows($m, "SELECT attribute_group_id id FROM oc_attribute_group_description WHERE language_id=" . ATTR_LANG_RU . " AND name=" . e($m, ATTR_EXT_GROUP[0]) . " ORDER BY id LIMIT 1");
    if ($r) return (int)$r[0]['id'];
    if (!$create) return 0;
    $s = rows($m, "SELECT MAX(sort_order) s FROM oc_attribute_group");
    q($m, "INSERT INTO oc_attribute_group SET sort_order=" . ((int)$s[0]['s'] + 1));
    $g = (int)$m->insert_id;
    q($m, "INSERT INTO oc_attribute_group_description (attribute_group_id, language_id, name) VALUES ($g, " . ATTR_LANG_RU . ", " . e($m, ATTR_EXT_GROUP[0]) . "), ($g, " . ATTR_LANG_UK . ", " . e($m, ATTR_EXT_GROUP[1]) . ")");
    return $g;
}

/** Create an attribute (group 8 unless told) with both names (admin form), return its id. */
function attr_create($m, $name_ru, $name_uk, $group = ATTR_GROUP_ID) {
    q($m, "INSERT INTO oc_attribute SET attribute_group_id=" . (int)$group . ", sort_order=0");
    $aid = (int)$m->insert_id;
    q($m, "INSERT INTO oc_attribute_description (attribute_id, language_id, name) VALUES
        ($aid, " . ATTR_LANG_RU . ", " . e($m, oc_fit($name_ru, 64)) . "), ($aid, " . ATTR_LANG_UK . ", " . e($m, oc_fit($name_uk, 64)) . ")");
    return $aid;
}

/** Write one card row in both languages, texts stored the admin way. */
function attr_write_row($m, $pid, $aid, $text_ru, $text_uk) {
    q($m, "INSERT INTO oc_product_attribute (product_id, attribute_id, language_id, text) VALUES
        (" . (int)$pid . ", " . (int)$aid . ", " . ATTR_LANG_RU . ", " . e($m, oc($text_ru)) . "),
        (" . (int)$pid . ", " . (int)$aid . ", " . ATTR_LANG_UK . ", " . e($m, oc($text_uk)) . ")");
}

/**
 * Last check of the attribute rows of imported cards, inside the import transaction: throws, so the caller rolls back.
 * Every group-8 attribute of a card must have a non-empty RU and UK row, no markup, no wrong-language letters.
 */
function verify_import_attrs($m, $ids) {
    $in = implode(',', array_map('intval', $ids));
    $bad = array(); $n = 0;
    $cur = array();
    foreach (rows($m, "SELECT pa.product_id, pa.attribute_id, pa.language_id, pa.text FROM oc_product_attribute pa
                       JOIN oc_attribute a ON a.attribute_id=pa.attribute_id AND a.attribute_group_id=" . ATTR_GROUP_ID . "
                       WHERE pa.product_id IN ($in) AND pa.language_id IN (" . ATTR_LANG_RU . "," . ATTR_LANG_UK . ")") as $r)
        $cur[$r['product_id'] . '/' . $r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']);
    foreach ($cur as $k => $t) {
        $n++;
        $a = array('name_ru' => 'x', 'name_uk' => 'x', 'text_ru' => isset($t[ATTR_LANG_RU]) ? trim($t[ATTR_LANG_RU]) : '',
                   'text_uk' => isset($t[ATTR_LANG_UK]) ? trim($t[ATTR_LANG_UK]) : '');
        if ($why = attr_row_defect($a)) $bad[] = "$k: $why";
    }
    if ($bad) throw new RuntimeException(count($bad) . ' attribute defects: ' . implode('; ', array_slice($bad, 0, 10)));
    say("attribute check: ok ($n attributes)");
}
