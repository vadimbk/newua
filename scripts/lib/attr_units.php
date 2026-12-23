<?php
/**
 * Units in group-8 attribute names and values (2026-12-19, owner: "слей атрибуты с единицами"). Require it, never run it.
 * Name = "<base>, <unit>" or "<base> (<unit>)" with a unit from UNITS (per language: RU "год" = year, UK "год" = hours).
 * attr_unit_fold() turns a unit-less supplier param ("Гарантія" = "12 місяців") into the attribute with the unit
 * ("Гарантия, мес." = "12") when the DB has such a sibling, the same rule the merge on ls/prod used
 * (blog_audit_w2/cards/attrs_other/units_merge.php): the value must end with a unit of the sibling class in both
 * languages and carry the same number; a plain number goes only to a count sibling ("шт"/"ед.").
 */
require_once __DIR__ . '/attr_common.php';

// unit class => [RU spellings, UK spellings]; compared lower-case, without a trailing dot and inner spaces
const UNITS = array(
    'mm' => array(array('мм', 'mm'), array('мм', 'mm')), 'cm' => array(array('см', 'cm'), array('см', 'cm')),
    'm' => array(array('м', 'm', 'метр', 'метра', 'метров'), array('м', 'm', 'метр', 'метри', 'метрів')), 'km' => array(array('км'), array('км')),
    'mm2' => array(array('мм2', 'мм²', 'кв.мм'), array('мм2', 'мм²', 'кв.мм')),
    'm3' => array(array('м.куб', 'куб.м', 'м3', 'м³', 'куб'), array('м.куб', 'куб.м', 'м3', 'м³', 'куб')),
    'kg' => array(array('кг', 'kg'), array('кг', 'kg')), 't' => array(array('т', 'тонн', 'тонна', 'тонны'), array('т', 'тонн', 'тонна', 'тони')),
    'g' => array(array('г', 'гр', 'грамм'), array('г', 'гр', 'грам')),
    'w' => array(array('вт', 'w'), array('вт', 'w')), 'kw' => array(array('квт', 'kw'), array('квт', 'kw')), 'kva' => array(array('ква', 'kva'), array('ква', 'kva')),
    'v' => array(array('в', 'v'), array('в', 'v')), 'kv' => array(array('кв'), array('кв')), 'a' => array(array('а', 'a'), array('а', 'a')), 'ma' => array(array('ма', 'ma'), array('ма', 'ma')),
    'ah' => array(array('ач', 'а/ч', 'а·ч', 'ah', 'аг'), array('аг', 'а·год', 'ач', 'а/ч', 'ah', 'а/год')), 'mah' => array(array('мач', 'mah', 'ма·ч', 'маг'), array('маг', 'ма·год', 'мач', 'mah')),
    'l' => array(array('л', 'литр', 'литров'), array('л', 'літр', 'літрів')), 'ml' => array(array('мл'), array('мл')),
    'lmin' => array(array('л/мин', 'л/м', 'l/мин', 'l/min'), array('л/хв', 'л/м', 'l/хв', 'l/min')), 'm3h' => array(array('м3/ч', 'м³/ч', 'куб.м/ч'), array('м3/год', 'м³/год', 'куб.м/год')),
    'atm' => array(array('атм'), array('атм')), 'bar' => array(array('бар', 'bar'), array('бар', 'bar')), 'mpa' => array(array('мпа', 'mpa'), array('мпа', 'mpa')),
    'nm' => array(array('нм', 'н·м', 'н*м', 'nm'), array('нм', 'н·м', 'н*м', 'nm')), 'rpm' => array(array('об/мин', 'об./мин'), array('об/хв', 'об./хв')),
    'bpm' => array(array('уд/мин', 'уд./мин'), array('уд/хв', 'уд./хв')),
    'pcs' => array(array('шт', 'ед'), array('шт', 'од')),
    'month' => array(array('мес', 'месяц', 'месяца', 'месяцев'), array('міс', 'місяць', 'місяці', 'місяців')),
    'year' => array(array('год', 'года', 'годы', 'лет'), array('рік', 'роки', 'року', 'років')),
    'h' => array(array('ч', 'час', 'часа', 'часов'), array('год', 'година', 'години', 'годин')),
    'min' => array(array('мин', 'минут', 'минуты'), array('хв', 'хвилин', 'хвилини')), 's' => array(array('с', 'сек', 'секунд'), array('с', 'сек', 'секунд')),
    'hz' => array(array('гц', 'hz'), array('гц', 'hz')), 'khz' => array(array('кгц', 'khz'), array('кгц', 'khz')), 'db' => array(array('дб', 'db'), array('дб', 'db')),
    'c' => array(array('°c', '°с'), array('°c', '°с')), 'deg' => array(array('град', 'градусов', '°'), array('град', 'градусів', '°')),  // angle vs temperature
    'inch' => array(array('дюйм', 'дюйма', 'дюймов', '"'), array('дюйм', 'дюйма', 'дюймів', '"')),
    'kn' => array(array('кн', 'kn'), array('кн', 'kn')), 'j' => array(array('дж', 'j'), array('дж', 'j')), 'lm' => array(array('лм', 'lm'), array('лм', 'lm')),
    'k' => array(array('к'), array('к')), 'ohm' => array(array('ом'), array('ом')), 'mohm' => array(array('мом'), array('мом')),
    'mpm' => array(array('м/мин'), array('м/хв')), 'ms' => array(array('м/с'), array('м/с')), 'ms2' => array(array('м/с²', 'м/с2'), array('м/с²', 'м/с2')),
);
function unorm($u) { return rtrim(preg_replace('/\s+/u', '', mb_strtolower(html_entity_decode($u, ENT_QUOTES, 'UTF-8'))), '.'); }
/** unit class of a spelling in language $l (2 RU, 3 UK), '' when not a unit */
function uclass($u, $l) {
    static $M = null;
    if ($M === null) foreach (UNITS as $c => $v) foreach (array(2 => $v[0], 3 => $v[1]) as $ll => $list) foreach ($list as $s) $M[$ll][unorm($s)] = $c;
    $k = unorm($u);
    return isset($M[$l][$k]) ? $M[$l][$k] : '';
}
/** array(base, unit class) of an attribute name */
function name_unit($n, $l) {
    $n = trim(oc_plain($n));
    if (preg_match('/^(.+?)\s*,\s*([^,]+?)\s*$/u', $n, $mm) && ($c = uclass($mm[2], $l)) !== '') return array($mm[1], $c);
    if (preg_match('/^(.+?)\s*\(\s*([^()]+?)\s*\)\s*$/u', $n, $mm) && ($c = uclass($mm[2], $l)) !== '') return array($mm[1], $c);
    return array($n, '');
}
/**
 * array(number part, unit class) of a value; class '' = plain number; null = not a number with a unit.
 * A range may repeat the unit after each number ("от -20 °C до +50 °C", "-10°C~55°C", "3 ч - 4 ч"): every unit must be
 * of one class, the number part keeps the words ("от -20 до +50").
 */
function value_unit($v, $l) {
    $v = trim(preg_replace('/\s+/u', ' ', oc_plain($v)));
    $v = preg_replace(array('/\x{2103}/u', '/°\s+([CcСс])(?![\p{L}])/u'), array('°С', '°$1'), $v);  // "℃", "° C"
    $num = '(?:(?:до|от|від|не более|не менее|не більше|не менше|max|min|макс\.?|мін\.?|мин\.?)\s*)?\d[\d\s.,\-\x{2013}xх×\/~±+]*';
    if (preg_match('/^(' . $num . ')$/u', $v)) return array(rtrim($v), '');
    if (preg_match('/^(' . $num . ')\s*([^\d\s][^\d]*)$/u', $v, $mm) && ($c = uclass($mm[2], $l)) !== '') return array(rtrim($mm[1], " -\u{2013}"), $c);
    // a range with the unit after several numbers
    if (!preg_match('/\d/u', $v)) return null;
    $cls = array();
    $rest = preg_replace_callback('/(\d)\s*(' . unit_alt($l) . ')\.?(?![\p{L}\d])/iu', function ($mm) use ($l, &$cls) { $cls[uclass($mm[2], $l)] = true; return $mm[1]; }, $v);
    if (count($cls) !== 1 || isset($cls[''])) return null;
    $n = '[-+±]?\s?\d+(?:[.,]\d+)?';
    $rest = trim(preg_replace('/\s+/u', ' ', $rest));
    if (!preg_match('/^(?:(?:от|від|до|не более|не менее|не більше|не менше|max|min)\s*)?' . $n . '(?:\s*(?:-|\x{2013}|~|\.\.\.?|\x{2026}|до|\/|;|,|x|х|×|\*)\s*' . $n . ')*$/iu', $rest)) return null;
    return array($rest, key($cls));
}
/** regex alternation of the unit spellings of language $l, longest first */
function unit_alt($l) {
    static $R = array();
    if (!isset($R[$l])) {
        $s = array(); foreach (UNITS as $v) foreach ($v[$l === 2 ? 0 : 1] as $x) $s[] = $x;
        usort($s, function ($a, $b) { return mb_strlen($b) <=> mb_strlen($a); });
        $R[$l] = implode('|', array_map(function ($x) { return str_replace('\\.', '\\.?', preg_quote($x, '/')); }, $s));
    }
    return $R[$l];
}
/** the numbers of a value in order ("от -20 до +50" and "від -20 до +50" -> "-20|50"), to compare RU with UK */
function num_sig($s) {
    preg_match_all('/[-]?\d+(?:[.,]\d+)?/u', str_replace(' ', '', oc_plain($s)), $mm);
    return implode('|', array_map(function ($x) { $x = str_replace(',', '.', $x); return strpos($x, '.') !== false ? rtrim(rtrim($x, '0'), '.') : $x; }, $mm[0]));
}
function num_norm($s) { return str_replace(array(' ', '.', "\u{2013}"), array('', ',', '-'), mb_strtolower($s)); }


/** Unit siblings of the DB: base key => unit class => array(ru name, uk name) of the attribute on most cards. */
function attr_unit_siblings($m) {
    $S = array(); $best = array();
    // one grouped count instead of a subquery per attribute (the per-row count scanned oc_product_attribute for every attribute: minutes)
    foreach (rows($m, "SELECT a.attribute_id id, r.name ru, u.name uk, COALESCE(c.n, 0) used
        FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
        JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3
        LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=a.attribute_id
        WHERE a.attribute_group_id=8") as $r) {
        list($br, $cr) = name_unit($r['ru'], 2); list($bu, $cu) = name_unit($r['uk'], 3);
        if ($cr === '' || $cr !== $cu) continue;
        $k = attr_key($br) . '|' . attr_loose_key($bu);
        if (!isset($best[$k][$cr]) || $r['used'] > $best[$k][$cr]) { $best[$k][$cr] = $r['used']; $S[$k][$cr] = array(oc_plain($r['ru']), oc_plain($r['uk'])); }
    }
    return $S;
}

const ATTR_PAIR_ALIAS_TSV = '/var/www/ls.radio-shop.com.ua/scripts/attr_pair_alias.tsv';
const ATTR_PLAIN_RULES_TSV = '/var/www/ls.radio-shop.com.ua/scripts/attr_plain_rules.tsv';

/**
 * Supplier attribute pairs with a wrong unit in the name (INTERTOOL feed: "Рабочее давление" with unit "°С",
 * "Материал" with "град"), 2026-12-19: the target pair, and the unit appended to a value that ends with a number
 * ("цилиндрический 6" -> "цилиндрический 6 мм"). The ls/prod attributes were merged the same way (units_rest.php).
 */
function attr_pair_alias($a) {
    static $M = null;
    if ($M === null) {
        $M = array();
        foreach (array_slice(file(ATTR_PAIR_ALIAS_TSV, FILE_IGNORE_NEW_LINES), 1) as $x) {
            $c = explode("\t", $x);
            if (count($c) >= 6 && $c[0] !== '') $M[attr_pair_key($c[0], $c[1])] = $c;
        }
    }
    $k = attr_pair_key($a['name_ru'], $a['name_uk']);
    if (!isset($M[$k])) return $a;
    $c = $M[$k];
    $a['name_ru'] = $c[2]; $a['name_uk'] = $c[3];
    foreach (array('text_ru' => $c[4], 'text_uk' => $c[5]) as $f => $suf)
        if ($suf !== '' && isset($a[$f]) && preg_match('/(?:^|[\s:x×х*\-])[-+]?\d+(?:[.,]\d+)?$/u', oc_plain($a[$f]))) $a[$f] .= $suf;
    if (isset($a['key'])) $a['key'] = attr_pair_key($a['name_ru'], $a['name_uk']);
    return $a;
}

/**
 * Unit class for a plain number ("12") of a unit-less attribute, decided per attribute and product category
 * (scripts/attr_plain_rules.tsv, first matching row wins): '' = no rule, 'stay' = keep it unit-less.
 * Shoe sizes 36-48 and glove sizes 7-11 sit under "Размер" with wrench sizes in mm, hence the category.
 */
function attr_plain_rule($base_ru, $cat_ru, $value) {
    static $R = null;
    if ($R === null) {
        $R = array();
        foreach (array_slice(file(ATTR_PLAIN_RULES_TSV, FILE_IGNORE_NEW_LINES), 1) as $x) {
            $c = explode("\t", $x);
            if (count($c) >= 5 && $c[0] !== '') $R[attr_key($c[0])][] = $c;
        }
    }
    $k = attr_key($base_ru); $v = (float)str_replace(',', '.', $value);
    if (!isset($R[$k])) return '';
    foreach ($R[$k] as $c) {
        if ($c[1] !== '*' && attr_key($c[1]) !== attr_key((string)$cat_ru)) continue;
        if ($c[2] !== '' && $v < (float)$c[2]) continue;
        if ($c[3] !== '' && $v > (float)$c[3]) continue;
        return $c[4];
    }
    return '';
}

/**
 * A target array('name_ru', 'name_uk', 'text_ru', 'text_uk', ...) moved to its unit sibling when the rule allows; returns it.
 * $cat_ru = RU name of the product category (the first by name when there are several); without it plain numbers go
 * only to a count sibling.
 */
function attr_unit_fold($a, $S, $cat_ru = null) {
    $a = attr_pair_alias($a);
    list($br, $cr) = name_unit($a['name_ru'], 2); list($bu, $cu) = name_unit($a['name_uk'], 3);
    $k = attr_key($br) . '|' . attr_loose_key($bu);
    if ($cr !== '' || $cu !== '') {
        // the same unit spelled differently ("шт" / "ед.", "°" / "град"): the name of the DB attribute, value unchanged
        if ($cr === $cu && isset($S[$k][$cr]) && attr_pair_key($S[$k][$cr][0], $S[$k][$cr][1]) !== attr_pair_key($a['name_ru'], $a['name_uk'])) {
            $a['name_ru'] = $S[$k][$cr][0]; $a['name_uk'] = $S[$k][$cr][1];
            if (isset($a['key'])) $a['key'] = attr_pair_key($a['name_ru'], $a['name_uk']);
        }
        return $a;
    }
    if (empty($S[$k])) return $a;
    $vr = value_unit($a['text_ru'], 2); $vu = value_unit($a['text_uk'], 3);
    if ($vr === null || $vu === null || $vr[1] !== $vu[1] || num_sig($vr[0]) !== num_sig($vu[0])) return $a;
    $c = $vr[1];
    if ($c === '') {
        if (isset($S[$k]['pcs'])) $c = 'pcs';
        elseif ($cat_ru !== null && preg_match('/^\d+(?:[.,]\d+)?$/', $vr[0]) && $vr[0] === $vu[0]) $c = attr_plain_rule($br, $cat_ru, $vr[0]);
        if ($c === '' || $c === 'stay') return $a;
    }
    if (!isset($S[$k][$c])) return $a;
    $a['name_ru'] = $S[$k][$c][0]; $a['name_uk'] = $S[$k][$c][1]; $a['text_ru'] = $vr[0]; $a['text_uk'] = $vu[0];
    if (isset($a['key'])) $a['key'] = attr_pair_key($a['name_ru'], $a['name_uk']);
    return $a;
}
