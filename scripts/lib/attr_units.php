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
    'm' => array(array('м', 'm', 'метр', 'метров'), array('м', 'm', 'метр', 'метрів')), 'km' => array(array('км'), array('км')),
    'mm2' => array(array('мм2', 'мм²', 'кв.мм'), array('мм2', 'мм²', 'кв.мм')),
    'm3' => array(array('м.куб', 'куб.м', 'м3', 'м³'), array('м.куб', 'куб.м', 'м3', 'м³')),
    'kg' => array(array('кг', 'kg'), array('кг', 'kg')), 't' => array(array('т', 'тонн', 'тонна', 'тонны'), array('т', 'тонн', 'тонна', 'тони')),
    'g' => array(array('г', 'гр', 'грамм'), array('г', 'гр', 'грам')),
    'w' => array(array('вт', 'w'), array('вт', 'w')), 'kw' => array(array('квт', 'kw'), array('квт', 'kw')), 'kva' => array(array('ква', 'kva'), array('ква', 'kva')),
    'v' => array(array('в', 'v'), array('в', 'v')), 'kv' => array(array('кв'), array('кв')), 'a' => array(array('а', 'a'), array('а', 'a')), 'ma' => array(array('ма', 'ma'), array('ма', 'ma')),
    'ah' => array(array('ач', 'а/ч', 'а·ч', 'ah', 'аг'), array('аг', 'а·год', 'ач', 'а/ч', 'ah', 'а/год')), 'mah' => array(array('мач', 'mah', 'ма·ч', 'маг'), array('маг', 'ма·год', 'мач', 'mah')),
    'l' => array(array('л', 'литр', 'литров'), array('л', 'літр', 'літрів')), 'ml' => array(array('мл'), array('мл')),
    'lmin' => array(array('л/мин'), array('л/хв')), 'm3h' => array(array('м3/ч', 'м³/ч', 'куб.м/ч'), array('м3/год', 'м³/год', 'куб.м/год')),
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
/** array(number part, unit class) of a value; class '' = plain number; null = not a number with a unit */
function value_unit($v, $l) {
    $v = trim(preg_replace('/\s+/u', ' ', oc_plain($v)));
    $num = '(?:(?:до|от|від|не более|не менее|не більше|не менше|max|min|макс\.?|мін\.?|мин\.?)\s*)?\d[\d\s.,\-\x{2013}xх×\/~±+]*';
    if (preg_match('/^(' . $num . ')$/u', $v)) return array(rtrim($v), '');
    if (preg_match('/^(' . $num . ')\s*([^\d\s][^\d]*)$/u', $v, $mm) && ($c = uclass($mm[2], $l)) !== '') return array(rtrim($mm[1], " -\u{2013}"), $c);
    return null;
}
function num_norm($s) { return str_replace(array(' ', '.', "\u{2013}"), array('', ',', '-'), mb_strtolower($s)); }


/** Unit siblings of the DB: base key => unit class => array(ru name, uk name) of the attribute on most cards. */
function attr_unit_siblings($m) {
    $S = array(); $best = array();
    foreach (rows($m, "SELECT a.attribute_id id, r.name ru, u.name uk, (SELECT COUNT(*) FROM oc_product_attribute pa WHERE pa.attribute_id=a.attribute_id) used
        FROM oc_attribute a JOIN oc_attribute_description r ON r.attribute_id=a.attribute_id AND r.language_id=2
        JOIN oc_attribute_description u ON u.attribute_id=a.attribute_id AND u.language_id=3 WHERE a.attribute_group_id=8") as $r) {
        list($br, $cr) = name_unit($r['ru'], 2); list($bu, $cu) = name_unit($r['uk'], 3);
        if ($cr === '' || $cr !== $cu) continue;
        $k = attr_key($br) . '|' . attr_loose_key($bu);
        if (!isset($best[$k][$cr]) || $r['used'] > $best[$k][$cr]) { $best[$k][$cr] = $r['used']; $S[$k][$cr] = array(oc_plain($r['ru']), oc_plain($r['uk'])); }
    }
    return $S;
}

/** A target array('name_ru', 'name_uk', 'text_ru', 'text_uk', ...) moved to its unit sibling when the rule allows; returns it. */
function attr_unit_fold($a, $S) {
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
    if ($vr === null || $vu === null || $vr[1] !== $vu[1] || num_norm($vr[0]) !== num_norm($vu[0])) return $a;
    $c = $vr[1] === '' ? 'pcs' : $vr[1];
    if (!isset($S[$k][$c])) return $a;
    $a['name_ru'] = $S[$k][$c][0]; $a['name_uk'] = $S[$k][$c][1]; $a['text_ru'] = $vr[0]; $a['text_uk'] = $vu[0];
    if (isset($a['key'])) $a['key'] = attr_pair_key($a['name_ru'], $a['name_uk']);
    return $a;
}
