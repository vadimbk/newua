<?php
/**
 * Move "Name: value" / "Name - value" list items from product descriptions into group-8 attributes (RU+UK).
 * Owner 2026-12-20: parameters written as description text instead of attributes; start with YATO. lsphp74.
 *
 *   plan     --config=<config.php> --out=<dir> (--manufacturer=<id> | --ids=1,2) [--stock-first]
 *            [--names=<names_*.tsv>] [--min-new=N]: decisions per name (new/rename, map to an attribute with an optional
 *            unit to strip, skip); a new name pair is created only when it lands on at least N cards (owner 2026-12-20: 3)
 *            read only: writes <dir>/plan.json and TSV reports (cards.tsv, items.tsv, new_attrs.tsv)
 *   apply    --config=<config.php> --plan=<dir>/plan.json --save=<dir> (--ids=1,2 | --limit=N | --all)
 *            one transaction; every card is compared with its plan snapshot first and the run STOPS on any difference;
 *            backup + journal in <save>; checked by reading the rows back
 *   rollback --config=<config.php> --journal=<save>/journal_<ts>.json
 *            restores descriptions (only where they still equal what apply wrote), deletes the inserted rows and the
 *            attributes apply created when nothing else uses them
 *
 * Rules (2026-12-20):
 * - only <li> items; RU and UK descriptions must have the same number of <li>, items are paired by position, and the
 *   numbers in both values must be equal; anything else stays in the text;
 * - not moved: kit contents (list after "комплект/в наборе/включает..." or "<item>: N шт" values), identification
 *   (артикул, модель, бренд, производитель), prose (long values), a name that occurs twice in one card;
 * - attribute names matched to existing ones (attr_find loose + attr_unit_fold, the import rules), new name pairs created;
 * - the card already has the attribute: same value -> the item is only removed from the text; other value -> kept in
 *   the text and reported as a conflict;
 * - a list left empty is removed with its heading ("Характеристики:", "Основная информация:" ...);
 * - descriptions keep their storage form (plain or HTML-escaped, see memory project_desc_dual_storage_form); a row whose
 *   escaped form does not round-trip exactly is skipped.
 */
require_once dirname(__DIR__) . '/lib/attr_units.php';
// any PHP warning (a broken pattern returns false and would silently skip rows) stops the run
set_error_handler(function ($no, $msg, $file, $line) { throw new ErrorException($msg, 0, $no, $file, $line); });

const KIT_HEAD = '/(комплект|в\s+наборе|у\s+наборі|в\s+наборі|набор\s+включ|набір\s+включ|включает|включає|содержимое|вміст|входит|входить|поставк|состав\s+набора|склад\s+набору)/iu';
const NAME_SKIP = '/^(в\s+комплект|у\s+комплект|комплект|в\s+набор|у\s+набор|набор|набір|включа|содерж|вміст|примечан|примітк|внимани|увага|примен|застосув|назначен|призначен|преимущ|переваг|особенн|особлив|артикул|код\b|модель|бренд|марка\b|производител(?!ьност)|виробник\b|торгов)/iu';
const HEAD_WORDS = '/(характеристик|параметр|информац|інформац|специфик|специфік|техническ|технічн|данные|дані)/iu';

function plain_text($html) {
    $t = preg_replace('#<br\s*/?>#i', ' ', $html);
    $t = html_entity_decode(strip_tags($t), ENT_QUOTES | ENT_HTML5, 'UTF-8');
    $t = str_replace("\xc2\xa0", ' ', $t);
    return trim(preg_replace('/\s+/u', ' ', $t));
}

/** Stored description -> [form, html] or [null, why]. form: 'plain' or 'esc' (htmlspecialchars of the markup). */
function desc_open($raw) {
    if ($raw === '' || $raw === null) return array(null, 'empty');
    $has_tag = strpos($raw, '<') !== false; $has_esc = stripos($raw, '&lt;') !== false;
    if ($has_tag) return array('plain', $raw);
    if (!$has_esc) return array(null, 'no markup');
    foreach (array(ENT_COMPAT, ENT_QUOTES) as $f) {
        $html = htmlspecialchars_decode($raw, $f);
        if (htmlspecialchars($html, $f, 'UTF-8', true) === $raw) return array('esc' . $f, $html);
    }
    return array(null, 'escaped form does not round-trip');
}
function desc_close($form, $html) {
    if ($form === 'plain') return $html;
    return htmlspecialchars($html, (int)substr($form, 3), 'UTF-8', true);
}

/** All <li> of a description: list of [full match, offset, content]. */
function lis($html) {
    if (preg_match_all('#<li\b[^>]*>(.*?)</li>[ \t\r\n]*#is', $html, $m, PREG_OFFSET_CAPTURE | PREG_SET_ORDER) === false) return null;
    $out = array();
    foreach ($m as $x) $out[] = array($x[0][0], $x[0][1], $x[1][0]);
    return $out;
}

/** One <li> -> [name, value] or a reason string. $kit: the list is a kit list. */
function li_param($content, $kit) {
    if (preg_match('#<(ul|ol|li|table|p|div|img)\b#i', $content)) return 'nested markup';
    $t = plain_text($content);
    if (!preg_match('/^(\p{L}[^:]{0,59}?)\s*:\s*(\S.*)$/u', $t, $m) &&
        !preg_match('/^(\p{L}[^:\x{2013}\x{2014}]{0,59}?)\s+[-\x{2013}\x{2014}]\s+(\S.*)$/u', $t, $m)) return 'not a parameter';
    $name = trim($m[1]); $val = trim(preg_replace('/[\s.;,]+$/u', '', $m[2]));
    if ($kit) return 'kit list';
    if (preg_match(NAME_SKIP, $name)) return 'skipped name';
    if (count(preg_split('/\s+/u', $name)) > 6) return 'long name';
    if ($val === '' || mb_strlen($val) > 100) return 'long value';
    if (!preg_match('/\d/u', $val) && (mb_strlen($val) > 60 || count(preg_split('/\s+/u', $val)) > 6)) return 'prose value';
    if (preg_match('/^\d+\s*(шт|ед|од)\.?$/u', $val) && !preg_match('/(количеств|кількіст|число)/iu', $name)) return 'kit item';
    return array(mb_strtoupper(mb_substr($name, 0, 1)) . mb_substr($name, 1), $val);
}

/** True when the list holding the <li> at $off is a kit list (heading text before its <ul>/<ol>). */
function in_kit($html, $off) {
    $p1 = strripos(substr($html, 0, $off), '<ul'); $p2 = strripos(substr($html, 0, $off), '<ol');
    $p = max($p1 === false ? -1 : $p1, $p2 === false ? -1 : $p2);
    if ($p < 0) return false;
    $before = plain_text(substr($html, max(0, $p - 300), min(300, $p)));
    return (bool)preg_match(KIT_HEAD, mb_substr($before, -80));
}

/** Remove the given <li> matches (by offset), then empty lists with their heading. */
function cut($html, $cut) {
    krsort($cut);
    foreach ($cut as $off => $len) $html = substr($html, 0, $off) . substr($html, $off + $len);
    $re = '#(?:(?<=>)|^)([ \t\r\n]*)(?:<(?:strong|b|h[1-6]|p)\b[^>]*>)?([^<>]{0,100}?)(?:</(?:strong|b|h[1-6]|p)>)?[ \t\r\n]*<(ul|ol)\b[^>]*>[ \t\r\n]*</\3>#iu';
    $out = preg_replace_callback($re, function ($m) {
        $h = plain_text($m[2]);
        if ($h !== '' && (preg_match('/:$/u', $h) || preg_match(HEAD_WORDS, $h)) && mb_strlen($h) <= 100) return $m[1];
        return $m[1] . $m[2];   // keep a non-heading text, drop only the empty list (and its wrapper tags, none expected)
    }, $html);
    if ($out === null) throw new RuntimeException('preg error ' . preg_last_error());
    // the heading may sit in its own <p> that is now empty, or leave <br> pairs at the very end
    $out = preg_replace('#<p\b[^>]*>[ \t\r\n]*(?:&nbsp;)?[ \t\r\n]*</p>#i', '', $out);
    $out = preg_replace('#(?:[ \t\r\n]|<br\s*/?>|&nbsp;)+$#i', '', $out);
    if ($out === null) throw new RuntimeException('preg error ' . preg_last_error());
    return $out;
}

function snap($m, $pid) {
    $d = array();
    foreach (rows($m, "SELECT language_id l, description d FROM oc_product_description WHERE product_id=" . (int)$pid . " AND language_id IN (2,3)") as $r) $d[$r['l']] = $r['d'];
    $a = rows($m, "SELECT attribute_id, language_id, text FROM oc_product_attribute WHERE product_id=" . (int)$pid . " ORDER BY attribute_id, language_id");
    return array('desc' => $d, 'attrs' => $a, 'md5' => md5(json_encode(array($d, $a))));
}

function tsv($f, $rows) {
    $h = fopen($f, 'w');
    foreach ($rows as $r) fwrite($h, implode("\t", array_map(function ($x) { return str_replace(array("\t", "\n", "\r"), ' ', (string)$x); }, $r)) . "\n");
    fclose($h);
}

/** Unit alternatives (RU and UK spellings) for the "strip" column of the names list. */
const STRIP_UNITS = array(
    'В' => 'В', 'кг' => 'кг', 'г' => 'г', 'мм' => 'мм', 'см' => 'см', 'м' => 'м', 'бар' => 'бар', 'Нм' => '(?:Нм|Н\s*·\s*м|N\s*·?\s*m)',
    'шт' => '(?:шт|ед|од|единиц|одиниць)', 'л' => '(?:л|литр(?:а|ов)?|літр(?:а|и|ів)?)', 'лм' => '(?:лм|люмен(?:ов|ів)?|lm)', 'К' => '[КK]',
    'ч' => '(?:ч|час(?:а|ов)?|год(?:ин[аи]?)?)', 'м/с' => 'м\s*/\s*с(?:ек)?', 'м/с2' => 'м\s*/\s*с(?:²|2)', 'г/ч' => 'г\s*/\s*(?:ч|час|год)',
    'см3' => '(?:см3|см³|куб\.?\s*см)',
    'об/мин' => '(?:об\s*/\s*(?:мин|хв)|(?:мин|хв)\s*[⁻-]\s*[¹1]|оборотов в минуту|обертів на хвилину)',
    'уд/мин' => '(?:уд\s*/\s*(?:мин|хв)|(?:мин|хв)\s*[⁻-]\s*[¹1])',
);

/** Names list (scripts/desc_to_attr/names_*.tsv): RU name (cleaned, after unit folding) -> decision. */
function names_load($f) {
    $N = array();
    foreach (array_slice(file($f, FILE_IGNORE_NEW_LINES), 1) as $x) {
        if (trim($x) === '') continue;
        $c = array_pad(explode("\t", $x), 6, '');
        if (!in_array($c[2], array('new', 'map', 'skip'), true)) fail("names list: bad action in: $x");
        if ($c[4] !== '' && !isset(STRIP_UNITS[$c[4]])) fail("names list: unknown unit $c[4]");
        $N[attr_key($c[0])][$c[1] === '*' ? '*' : attr_key($c[1])] = array('action' => $c[2], 'target' => $c[3], 'strip' => $c[4], 'vfix' => $c[5]);
    }
    return $N;
}

/** Value without the unit $u (both languages), null when the value is not "<number...> <unit>". */
function strip_unit($v, $u) {
    if ($u === 'шт' && preg_match('/^\d+$/', $v)) return $v;   // a count may come without the unit
    if (!preg_match('#^(.*?[\d)"\'½¼¾])\s*' . STRIP_UNITS[$u] . '\.?$#u', $v, $m)) return null;
    $r = trim($m[1]);
    // only a number, a range or a list of numbers may lose its unit ("110 мм, внутренняя: 80" stays in the text)
    return preg_match('#^[\d\s.,~±+/()"\'xх×*-]+$#u', str_replace(array("\u{2013}", "\u{2014}"), '-', $r)) ? $r : null;
}

/** attr_clean_value() runs strip_tags(), which eats "<1 с ..." and "<85%"; comparison signs before a number are protected. */
function clean_value($s) {
    $s = preg_replace('/<(?=\s*[\d=.,])/u', "\x02", html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8'));
    $s = preg_replace('/>(?=\s*[\d=.,])/u', "\x03", $s);
    return strtr(attr_clean_value($s), array("\x02" => '<', "\x03" => '>'));
}

/** attr_row_defect() without the false "markup" for "<85%" / ">70". */
function row_defect($a) {
    foreach (array('text_ru', 'text_uk') as $k) $a[$k] = preg_replace('/[<>](?=\s*[\d=.,])/u', '', $a[$k]);
    return attr_row_defect($a);
}

/** Number signature for comparing RU with UK and text with a card value: superscripts and dashes folded first
 *  ("г/м²" = "г/м2", "12 - 1000" = "12 \u{2013} 1000"); without this 2026-12-21 reported ~260 false mismatches. */
function sig($s) {
    $s = strtr(oc_plain($s), array('²' => '2', '³' => '3', "\u{2013}" => '-', "\u{2014}" => '-', "\u{2212}" => '-'));
    return num_sig(preg_replace('/\s*-\s*/u', '-', $s));
}

/** The card already holds this value: same text, or the same numbers in the same unit class (a unit attribute often
 *  stores "5 м" under "Длина, м" while the moved text is "5"). */
function same_value($card, $text, $name) {
    if (attr_key($card) === attr_key($text)) return true;
    $vc = value_unit($card, 2); $vt = value_unit($text, 2); $nc = name_unit($name, 2)[1];
    if ($vc === null || $vt === null || sig($vc[0]) === '' || sig($vc[0]) !== sig($vt[0])) return false;
    $cls = array_filter(array($vc[1], $vt[1], $nc), 'strlen');
    return count(array_unique($cls)) <= 1;
}

/** Candidate rows of one card: [D, items, kept report rows] or a reason string. Decisions from the names list applied. */
function card_items($pid, $sn, $idx, $S, $N, $m) {
    $D = array();
    foreach (array(2, 3) as $l) {
        list($form, $html) = desc_open(isset($sn['desc'][$l]) ? $sn['desc'][$l] : '');
        if ($form === null) return "lang $l: $html";
        $li = lis($html); if ($li === null) return "lang $l: preg error";
        $D[$l] = array('form' => $form, 'html' => $html, 'li' => $li);
    }
    if (!count($D[2]['li']) && !count($D[3]['li'])) return 'no list items';
    if (count($D[2]['li']) !== count($D[3]['li'])) return 'RU ' . count($D[2]['li']) . ' list items, UK ' . count($D[3]['li']);
    $items = array(); $rep = array();
    foreach ($D[2]['li'] as $i => $lr) {
        $lu = $D[3]['li'][$i];
        $pr = li_param($lr[2], in_kit($D[2]['html'], $lr[1])); $pu = li_param($lu[2], in_kit($D[3]['html'], $lu[1]));
        if (!is_array($pr) || !is_array($pu)) {
            if (is_array($pr) || is_array($pu) || $pr !== 'not a parameter') $rep[] = array($pid, 'keep: ' . (is_array($pr) ? "UK $pu" : "RU $pr"), '', '', '', '', '', '', '', plain_text($lr[2]));
            continue;
        }
        $keep = function ($why, $a) use (&$rep, $pid, $lr) { $rep[] = array($pid, "keep: $why", '', '', $a['name_ru'], $a['name_uk'], $a['text_ru'], $a['text_uk'], '', plain_text($lr[2])); };
        $a = array('name_ru' => attr_clean_name($pr[0]), 'name_uk' => attr_clean_name($pu[0]), 'text_ru' => clean_value($pr[1]), 'text_uk' => clean_value($pu[1]));
        if (sig($pr[1]) !== sig($pu[1])) { $keep('numbers differ', $a); continue; }
        $a['text_uk'] = attr_uk_mt_fix($a['text_uk'], $a['text_ru']);
        $a = attr_unit_fold($a, $S, null);
        if ($bad = row_defect($a)) { $keep($bad, $a); continue; }
        $how = ''; $aid = attr_find($idx, $a['name_ru'], $a['name_uk'], true, $how);
        if (!$aid) {
            $kr = attr_key($a['name_ru']); $ku = attr_key($a['name_uk']);
            $d = isset($N[$kr][$ku]) ? $N[$kr][$ku] : (isset($N[$kr]['*']) ? $N[$kr]['*'] : null);
            if ($d && $d['action'] === 'skip') { $keep('names list: skip', $a); continue; }
            if ($d && $d['vfix'] !== '') { list($f, $t) = explode('=>', $d['vfix']); foreach (array('text_ru', 'text_uk') as $k) if ($a[$k] === $f) $a[$k] = $t; }
            if ($d && $d['strip'] !== '') {
                $vr = strip_unit($a['text_ru'], $d['strip']); $vu = strip_unit($a['text_uk'], $d['strip']);
                if ($vr === null || $vu === null || sig($vr) !== sig($vu)) { $keep('names list: unit ' . $d['strip'] . ' not matched', $a); continue; }
                $a['text_ru'] = $vr; $a['text_uk'] = $vu;
            }
            if ($d && $d['action'] === 'map') {
                $aid = (int)$d['target']; if (!isset($idx['names'][$aid])) throw new RuntimeException("names list: attribute $aid not in group 8");
                $how = 'names list';
            } elseif ($d && $d['target'] !== '') {
                list($a['name_ru'], $a['name_uk']) = explode('|', $d['target']);
                $aid = attr_find($idx, $a['name_ru'], $a['name_uk'], false, $how);
                if ($aid) $how = 'names list rename';
            }
        }
        if ($aid) { $a['name_ru'] = $idx['names'][$aid]['ru']; $a['name_uk'] = $idx['names'][$aid]['uk']; }
        $a['aid'] = $aid; $a['how'] = $aid ? $how : 'new'; $a['key'] = $aid ? "a$aid" : attr_pair_key($a['name_ru'], $a['name_uk']);
        $a['cut'] = array(2 => array($lr[1], strlen($lr[0])), 3 => array($lu[1], strlen($lu[0])));
        $a['li_ru'] = plain_text($lr[2]);
        $items[] = $a;
    }
    return array($D, $items, $rep);
}

function plan($o) {
    $m = db_connect(need($o, 'config'), true);
    $out = need($o, 'out'); if (!is_dir($out) && !mkdir($out, 0775, true)) fail("cannot create $out");
    $N = isset($o['names']) ? names_load($o['names']) : array();
    $min_new = isset($o['min-new']) ? (int)$o['min-new'] : 1;
    if (isset($o['ids'])) $where = 'p.product_id IN (' . implode(',', array_map('intval', explode(',', $o['ids']))) . ')';
    else $where = 'p.manufacturer_id=' . (int)need($o, 'manufacturer');
    $cards = rows($m, "SELECT p.product_id id, p.quantity q, p.status s, d.name n FROM oc_product p
                       JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=2 WHERE $where
                       ORDER BY " . (isset($o['stock-first']) ? 'p.quantity>0 DESC, p.status DESC, ' : '') . 'p.product_id');
    $idx = attr_index($m); $S = attr_unit_siblings($m);
    $plan = array('db' => $m->db_name, 'created' => date('c'), 'names' => isset($o['names']) ? $o['names'] : '', 'min_new' => $min_new, 'cards' => array());
    $R_cards = array(array('id', 'qty', 'status', 'name', 'result', 'write', 'dup', 'conflict', 'kept', 'why'));
    $R_items = array(array('id', 'action', 'attribute_id', 'how', 'name_ru', 'name_uk', 'text_ru', 'text_uk', 'card_value_ru', 'li_ru'));
    // pass 1: candidate rows of every card; how many cards each new name pair would get
    $C = array(); $freq = array();
    foreach ($cards as $c) {
        $pid = (int)$c['id']; $sn = snap($m, $pid);
        $r = card_items($pid, $sn, $idx, $S, $N, $m);
        $C[$pid] = array($sn, is_array($r) ? null : $r);
        if (!is_array($r)) continue;
        $seen = array();
        foreach ($r[1] as $a) if (!$a['aid'] && !isset($seen[$a['key']])) { $seen[$a['key']] = 1; $freq[$a['key']] = (isset($freq[$a['key']]) ? $freq[$a['key']] : 0) + 1; }
    }
    // pass 2: decide per card
    $newp = array();
    foreach ($cards as $c) {
        $pid = (int)$c['id']; list($sn, $why) = $C[$pid];
        $res = function ($r, $why = '', $w = 0, $d = 0, $cf = 0, $k = 0) use (&$R_cards, $c) { $R_cards[] = array($c['id'], $c['q'], $c['s'], html_entity_decode($c['n'], ENT_QUOTES, 'UTF-8'), $r, $w, $d, $cf, $k, $why); };
        if ($why !== null) { $res($why === 'no list items' ? 'none' : 'skip', $why); continue; }
        list($D, $items, $rep) = card_items($pid, $sn, $idx, $S, $N, $m);
        foreach ($rep as $x) $R_items[] = $x;
        $kept = count($rep);
        $have = array();
        foreach ($sn['attrs'] as $r) $have[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']);
        $cnt = array_count_values(array_map(function ($a) { return $a['key']; }, $items));
        $acts = array('write' => 0, 'dup' => 0, 'conflict' => 0); $cuts = array(2 => array(), 3 => array()); $moves = array();
        foreach ($items as $a) {
            $cv = $a['aid'] && isset($have[$a['aid']]) ? $have[$a['aid']] : null;
            if ($cnt[$a['key']] > 1) $act = 'keep: name twice in card';
            elseif (!$a['aid'] && $freq[$a['key']] < $min_new) $act = "keep: new name on {$freq[$a['key']]} cards";
            elseif ($cv === null) $act = 'write';
            elseif (isset($cv[2], $cv[3]) && same_value($cv[2], $a['text_ru'], $a['name_ru'])) $act = 'dup';
            else $act = 'conflict';
            $R_items[] = array($pid, $act, $a['aid'] ?: '', $a['how'], $a['name_ru'], $a['name_uk'], $a['text_ru'], $a['text_uk'], $cv ? (isset($cv[2]) ? $cv[2] : '(no RU row)') : '', $a['li_ru']);
            if (isset($acts[$act])) $acts[$act]++; else $kept++;
            if ($act !== 'write' && $act !== 'dup') continue;
            foreach (array(2, 3) as $l) $cuts[$l][$a['cut'][$l][0]] = $a['cut'][$l][1];
            if ($act === 'write') {
                $moves[] = array('aid' => $a['aid'], 'name_ru' => $a['name_ru'], 'name_uk' => $a['name_uk'], 'text_ru' => $a['text_ru'], 'text_uk' => $a['text_uk']);
                if (!$a['aid']) { $k = $a['key']; if (!isset($newp[$k])) $newp[$k] = array($a['name_ru'], $a['name_uk'], 0, $a['text_ru']); $newp[$k][2]++; }
            }
        }
        if (!$cuts[2]) { $res('none', 'nothing to move', 0, 0, $acts['conflict'], $kept); continue; }
        $new = array();
        foreach (array(2, 3) as $l) $new[$l] = desc_close($D[$l]['form'], cut($D[$l]['html'], $cuts[$l]));
        $plan['cards'][$pid] = array('md5' => $sn['md5'], 'qty' => (int)$c['q'], 'status' => (int)$c['s'], 'moves' => $moves, 'desc' => $new,
            'removed' => $acts['write'] + $acts['dup']);
        $res('move', '', $acts['write'], $acts['dup'], $acts['conflict'], $kept);
    }
    uasort($newp, function ($a, $b) { return $b[2] <=> $a[2]; });
    $R_new = array(array('name_ru', 'name_uk', 'cards', 'example_ru'));
    foreach ($newp as $x) $R_new[] = $x;
    file_put_contents("$out/plan.json", json_encode($plan, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
    tsv("$out/cards.tsv", $R_cards); tsv("$out/items.tsv", $R_items); tsv("$out/new_attrs.tsv", $R_new);
    $by = array(); foreach (array_slice($R_cards, 1) as $r) { $k = $r[4] . ($r[4] === 'skip' ? ': ' . preg_replace('/\d+/', 'N', $r[9]) : ''); $by[$k] = (isset($by[$k]) ? $by[$k] : 0) + 1; }
    arsort($by);
    $act = array(); foreach (array_slice($R_items, 1) as $r) { $k = preg_replace('/\d+/', 'N', $r[1]); $act[$k] = (isset($act[$k]) ? $act[$k] : 0) + 1; }
    arsort($act);
    $stock = 0; foreach ($plan['cards'] as $x) $stock += $x['qty'] > 0;
    say('cards: ' . count($cards) . ' | ' . json_encode($by, JSON_UNESCAPED_UNICODE) . " | to change: " . count($plan['cards']) . " (in stock $stock)");
    say('items: ' . json_encode($act, JSON_UNESCAPED_UNICODE));
    say('new attribute pairs: ' . count($newp) . ', rows on them: ' . array_sum(array_map(function ($x) { return $x[2]; }, $newp)));
    say("written: $out/plan.json, cards.tsv, items.tsv, new_attrs.tsv");
}

function apply_plan($o) {
    $P = json_decode(file_get_contents(need($o, 'plan')), true);
    if (!$P) fail('bad plan');
    $m = db_connect(need($o, 'config'));
    if ($m->db_name !== $P['db']) fail("plan is for DB $P[db], config is $m->db_name");
    $save = need($o, 'save'); if (!is_dir($save) && !mkdir($save, 0775, true)) fail("cannot create $save");
    $ids = array_keys($P['cards']);
    if (isset($o['ids'])) $ids = array_values(array_intersect($ids, array_map('intval', explode(',', $o['ids']))));
    elseif (isset($o['limit'])) $ids = array_slice($ids, 0, (int)$o['limit']);
    elseif (!isset($o['all'])) fail('--ids, --limit or --all is required');
    if (!$ids) fail('no cards selected');
    $ts = date('Ymd_His');
    // snapshot check before anything is written: STOP on any difference
    $before = array(); $diff = array();
    foreach ($ids as $pid) { $sn = snap($m, $pid); $before[$pid] = $sn; if ($sn['md5'] !== $P['cards'][$pid]['md5']) $diff[] = $pid; }
    if ($diff) fail(count($diff) . ' cards changed since the plan (' . implode(',', array_slice($diff, 0, 20)) . '): make a new plan');
    file_put_contents("$save/before_$ts.json", json_encode($before, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
    $J = array('db' => $m->db_name, 'ts' => $ts, 'cards' => array(), 'created_attributes' => array(), 'rows' => array());
    $idx = attr_index($m); $created = array();
    q($m, 'START TRANSACTION');
    try {
        foreach ($ids as $pid) {
            $c = $P['cards'][$pid];
            foreach ($c['moves'] as $mv) {
                $aid = (int)$mv['aid'];
                if (!$aid) {
                    $k = attr_pair_key($mv['name_ru'], $mv['name_uk']); $how = '';
                    if (isset($created[$k])) $aid = $created[$k];
                    elseif ($aid = attr_find($idx, $mv['name_ru'], $mv['name_uk'], false, $how)) {}
                    else { $aid = attr_create($m, $mv['name_ru'], $mv['name_uk']); $created[$k] = $aid; $J['created_attributes'][] = $aid; }
                }
                if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid LIMIT 1")) throw new RuntimeException("card $pid already has attribute $aid");
                attr_write_row($m, $pid, $aid, $mv['text_ru'], $mv['text_uk']);
                $J['rows'][] = array($pid, $aid);
            }
            foreach (array(2, 3) as $l)
                q($m, "UPDATE oc_product_description SET description=" . e($m, $c['desc'][$l]) . " WHERE product_id=$pid AND language_id=$l");
            $J['cards'][] = $pid;
        }
        // read back inside the transaction: descriptions exactly as planned, every new row present in both languages without defects
        foreach ($ids as $pid) {
            foreach (rows($m, "SELECT language_id l, description d FROM oc_product_description WHERE product_id=$pid AND language_id IN (2,3)") as $r)
                if ($r['d'] !== $P['cards'][$pid]['desc'][$r['l']]) throw new RuntimeException("card $pid lang $r[l]: description differs after write");
        }
        foreach ($J['rows'] as $x) {
            $t = array(); foreach (rows($m, "SELECT language_id, text FROM oc_product_attribute WHERE product_id=$x[0] AND attribute_id=$x[1]") as $r) $t[(int)$r['language_id']] = trim(oc_plain($r['text']));
            $why = row_defect(array('name_ru' => 'x', 'name_uk' => 'x', 'text_ru' => isset($t[2]) ? $t[2] : '', 'text_uk' => isset($t[3]) ? $t[3] : ''));
            if ($why) throw new RuntimeException("card $x[0] attribute $x[1]: $why");
        }
        q($m, 'COMMIT');
    } catch (Throwable $ex) {
        $m->query('ROLLBACK');
        fail('rolled back: ' . $ex->getMessage());
    }
    $J['after'] = array(); foreach ($ids as $pid) $J['after'][$pid] = snap($m, $pid)['md5'];
    file_put_contents("$save/journal_$ts.json", json_encode($J, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));
    say('applied: ' . count($J['cards']) . ' cards, ' . count($J['rows']) . ' attribute rows, ' . count($J['created_attributes']) . " new attributes; journal $save/journal_$ts.json");
}

function rollback($o) {
    $jf = need($o, 'journal'); $J = json_decode(file_get_contents($jf), true); if (!$J) fail('bad journal');
    $B = json_decode(file_get_contents(dirname($jf) . "/before_$J[ts].json"), true); if (!$B) fail('backup missing');
    $m = db_connect(need($o, 'config'));
    if ($m->db_name !== $J['db']) fail('journal is for another DB');
    $moved = array(); foreach ($J['cards'] as $pid) if (snap($m, $pid)['md5'] !== $J['after'][$pid]) $moved[] = $pid;
    if ($moved) fail(count($moved) . ' cards changed after apply (' . implode(',', array_slice($moved, 0, 20)) . '): restore them by hand from the backup');
    q($m, 'START TRANSACTION');
    try {
        foreach ($J['rows'] as $x) q($m, "DELETE FROM oc_product_attribute WHERE product_id=" . (int)$x[0] . " AND attribute_id=" . (int)$x[1]);
        foreach ($J['cards'] as $pid) foreach ($B[$pid]['desc'] as $l => $d)
            q($m, "UPDATE oc_product_description SET description=" . e($m, $d) . " WHERE product_id=" . (int)$pid . " AND language_id=" . (int)$l);
        foreach ($J['created_attributes'] as $aid) {
            if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE attribute_id=" . (int)$aid . " LIMIT 1")) { say("attribute $aid still used, kept"); continue; }
            q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=" . (int)$aid); q($m, "DELETE FROM oc_attribute WHERE attribute_id=" . (int)$aid);
        }
        foreach ($J['cards'] as $pid) if (snap($m, $pid)['md5'] !== $B[$pid]['md5']) throw new RuntimeException("card $pid differs from the backup after rollback");
        q($m, 'COMMIT');
    } catch (Throwable $ex) { $m->query('ROLLBACK'); fail('rollback aborted: ' . $ex->getMessage()); }
    say('rolled back ' . count($J['cards']) . ' cards');
}

if (get_included_files()[0] === __FILE__) {   // run as a command; required by fix_cards.php as a library
    $o = opts();
    if ($o['_cmd'] === 'plan') plan($o);
    elseif ($o['_cmd'] === 'apply') apply_plan($o);
    elseif ($o['_cmd'] === 'rollback') rollback($o);
    else fail('usage: plan|apply|rollback (see the header)');
}
