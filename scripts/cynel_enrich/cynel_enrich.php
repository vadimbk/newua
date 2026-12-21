<?php
/**
 * Enrich the Cynel cards (descriptions RU+UK, attributes, photos) with facts of the manufacturer's site cynel.com.pl
 * (product pages and TDS files, read 2026-12-21). lsphp74.
 *
 *   plan     --config=<config.php> --save=<dir>             - read only, writes <dir>/plan.json and prints a summary
 *   apply    --config=<config.php> --save=<dir>             - needs plan.json; stops when the cards changed since the plan
 *   rollback --config=<config.php> --journal=<before.json>  - put the old descriptions, attributes and photos back
 *
 * Data next to the script: facts.tsv (alloy, flux, diameter, weight per card), blocks_ru.tsv / blocks_uk.tsv (texts, UK by
 * AI Studio), images.tsv (exact photos). Photo sources: <dir>/img, copied to image/catalog/product/cynel/ as JPEG.
 * Attributes are matched by name pair, so the script works on ls and prod, where the attribute ids differ.
 */
require_once __DIR__ . '/../lib/attr_common.php';

const CY_DIR = 'catalog/product/cynel/';
// Physical data per alloy (TDS / product page): melting, tip, density, hardness, W/(m*K), uOhm*m, tensile N/mm2 (from kgf/cm2), elongation %
const CY_ALLOY = array(
    '60'   => array('Sn60Pb40', '183-190', '340-400', '8,50', '16', '49', '0,153', '52,5', '40', 'a_60', 'v_lead'),
    '63'   => array('Sn63Pb37', '183', '340-400', '8,40', '17', '50', '0,145', '51,5', '37', 'a_63', 'v_lead'),
    '62'   => array('Sn62Pb36Ag2', '179', '', '', '', '', '', '', '', 'a_62', 'v_lead'),
    'cu07' => array('Sn99,3Cu0,7', '227', '340-420', '7,31', '9', '66', '0,126', '29,4', '21', 'a_cu07', 'v_free'),
    '305'  => array('Sn96,5Ag3Cu0,5 (SAC305)', '217-220', '340-420', '7,38', '15', '58', '0,132', '49', '19', 'a_305', 'v_free'),
    '307'  => array('Sn99Cu0,7Ag0,3 (SAC0307)', '217-227', '340-420', '7,33', '14', '', '', '29,4', '22', 'a_307', 'v_free'),
    'ag37' => array('Sn96,3Ag3,7', '221', '', '', '', '', '', '', '', 'a_ag37', 'v_free'),
    'cu3'  => array('Sn97Cu3', '227-310', '330-370', '7,31', '11', '61', '0,118', '56,9', '20', 'a_cu3', 'v_free'),
);

function tsv_map($f) { $o = array(); foreach (file($f, FILE_IGNORE_NEW_LINES) as $l) if ($l !== '') { $c = explode("\t", $l); $o[$c[0]] = $c[1]; } return $o; }

/** Attribute targets and paragraphs of one card: array(attrs => [[ru, uk, text_ru, text_uk]], desc => [2 => html, 3 => html] or null). */
function card_target($f, $B) {
    $A = array(); $P = array(); $U = array(); // $U = blocks of the purpose, a paragraph of its own under a subheading (Vadym 2026-12-21)
    $both = function ($ru, $uk, $v) use (&$A) { if ($v !== '') $A[] = array($ru, $uk, $v, $v); };
    $blk = function ($ru, $uk, $k) use (&$A, $B) { $A[] = array($ru, $uk, $B[2][$k], $B[3][$k]); };
    $new = function ($n, $k) use (&$A, $B) { $A[] = array($B[2][$n], $B[3][$n], isset($B[2][$k]) ? $B[2][$k] : $k, isset($B[3][$k]) ? $B[3][$k] : $k); };
    $blk('Страна-производитель товара', 'Країна-виробник товару', 'v_pl');
    $blk('Страна регистрации бренда', 'Країна реєстрації бренду', 'v_pl');
    if ($f['alloy'] === 'paste') { $P = array(array('pa_1')); $U = array('use_paste'); }
    elseif ($f['alloy'] === 'rosin') {
        $both('Вес, г', 'Вага, г', '45'); $new('n_class', '1.1.3.B'); $new('n_exp', 'v_exp2d');
        $A[] = array('Температура плавления', 'Температура плавлення', 'выше 70 °C', 'понад 70 °C');
        $A[] = array('Плотность', 'Густина', '1,030-1,035 г/см3', '1,030-1,035 г/см3');
        $P = array(array('r_1'), array('r_2'), array('r_3')); $U = array('use_rosin');
    } elseif ($f['alloy'] === 'te410') {
        $both('Объем, мл', "Об'єм, мл", '1000'); $new('n_class', '2.2.3.A'); $new('n_exp', 'v_exp1');
        $A[] = array('Плотность', 'Густина', '0,802-0,812 г/см3', '0,802-0,812 г/см3');
        $blk('Упаковка', 'Упаковка', 'v_bottle');
        $P = array(array('te_1'), array('te_2'), array('te_3')); $U = array('use_te');
    } else {
        $a = CY_ALLOY[$f['alloy']]; $fx = $f['flux']; $rods = $f['pack'] === 'rods';
        $d = (float)str_replace(',', '.', $f['d_mm']);
        $tip = $a[2];
        if ($f['alloy'] === 'cu07' && $fx === 'sw26') $tip = '320-360';        // TDS Sn99,3Cu0,7 SW26
        if ($fx === 'none' && $f['alloy'] !== 'cu3') $tip = '';                // the maker gives it for the cored wire only
        $blk('Тип', 'Тип', 'v_solders');
        $blk('Вид', 'Вид', $a[10]);
        $both('Сплав', 'Сплав', $a[0]);
        $blk('Состав', 'Склад', 'c_' . $f['alloy']);
        $both('Диаметр, мм', 'Діаметр, мм', $f['d_mm'] === '1' ? '1,0' : $f['d_mm']);
        $both('Вес, г', 'Вага, г', $f['grams']);
        if (!$rods) $blk('Упаковка', 'Упаковка', $f['pack'] === 'tube' ? 'v_tube' : 'v_spool');
        $both('Температура плавления', 'Температура плавлення', $a[1] . ' °C');
        $new('n_flux', 'v_' . $fx);
        if ($f['pct'] !== '') $new('n_pct', $f['pct']);
        if (in_array($fx, array('sw26', 'evo', '113'), true)) $new('n_class', $fx === '113' ? '1.1.3' : '1.1.2');
        if ($tip !== '') $new('n_tip', $tip);
        if ($a[3] !== '') $both('Плотность', 'Густина', $a[3] . ' г/см3');
        if ($a[4] !== '') $both('Твердость', 'Твердість', $a[4] . ' HB');
        if ($a[5] !== '') $A[] = array('Теплопроводность', 'Теплопровідність', $a[5] . ' Вт/(м·К)', $a[5] . ' Вт/(м·К)');
        if ($a[6] !== '') $new('n_res', $a[6]);
        $both('Прочность на разрыв, Н/мм2', 'Міцність на розрив, Н/мм2', $a[7]);
        $both('Относительное удлинение на разрыв, %', 'Відносне подовження на розрив, %', $a[8]);
        if (!in_array($f['alloy'], array('62', 'ag37'), true)) $both('Стандарт', 'Стандарт', 'ISO 9453');
        $exp = '';
        if ($fx === 'sw26' && in_array($f['alloy'], array('60', '63', 'cu07'), true) || $fx === '113' && $f['alloy'] === '305') $exp = 'v_exp5';
        elseif (in_array($fx, array('113', 'evo'), true) && in_array($f['alloy'], array('cu07', '307'), true)) $exp = 'v_exp3';
        elseif ($f['alloy'] === 'cu3') $exp = 'v_expinf';
        if ($exp) $new('n_exp', $exp);
        $p1 = array($rods ? 'i_rods' : ($f['pack'] === 'tube' ? 'i_tube_flux' : ($fx === 'none' ? 'i_spool_solid' : 'i_spool_flux')));
        $U[] = $rods ? 'use_rods' : ($f['alloy'] === 'cu3' ? 'use_pipes' : (in_array($f['alloy'], array('60', '305'), true) ? 'use_' . $f['alloy'] : 'use_iron'));
        if (!$rods && $f['alloy'] !== 'cu3') $U[] = $d <= 0.56 ? 'd_thin' : ($d <= 1.2 ? 'd_mid' : 'd_thick');
        $p2 = array($a[9]); if ($tip !== '') $p2[] = 't_tip';
        $P = array($p1, $p2, array($rods ? 'f_none_rods' : ($f['alloy'] === 'cu3' ? 'u_copper' : 'f_' . $fx)));
    }
    $D = array();
    foreach (array(2 => 'г', 3 => 'г') as $l => $g) {
        $w = $f['grams'] === '1000' ? '1 кг' : $f['grams'] . ' ' . $g;
        $r = array('{alloy}' => isset($a) ? $a[0] : '', '{d}' => $f['d_mm'], '{w}' => $w, '{pct}' => $f['pct'], '{t}' => isset($tip) ? $tip : '');
        $par = function ($keys) use ($B, $l, $r) { return '<p>' . strtr(implode(' ', array_map(function ($k) use ($B, $l) { if (!isset($B[$l][$k])) fail("no block $k"); return $B[$l][$k]; }, $keys)), $r) . "</p>\n"; };
        $h = implode('', array_map($par, $P)) . '<h2>' . $B[$l]['h_use'] . "</h2>\n" . $par($U);
        if (strpos($h, '{') !== false || preg_match('/\s{2,}/', trim($h))) fail("bad text $f[pid]: $h");
        $D[$l] = trim($h);
    }
    return array('attrs' => $A, 'desc' => $D);
}

/** Extra range photo by alloy, flux and weight, when the exact list has nothing for it. */
function range_photo($f) {
    if ($f['pack'] !== 'spool' || (int)$f['grams'] < 100) return '';
    if ($f['alloy'] === '60' && $f['flux'] === 'sw26') return $f['grams'] === '1000' ? 'Sn60Pb40_uni.jpg' : 'sn60pb40-sw26-3szp-890-640.png';
    if ($f['alloy'] === '63' && $f['flux'] === 'in') return 'Sn63Pb37_uni.jpg';
    if ($f['alloy'] === 'cu07' && $f['flux'] === 'sw26') return 'sn99,3cu0,7-sw26-1,00mm-100g-250g-500g-890x640.png';
    if ($f['alloy'] === 'cu07' && $f['flux'] === '113') return 'Sn993Cu07_uni.jpg';
    return '';
}
function photo_name($f) { return CY_DIR . trim(preg_replace('/[^a-z0-9]+/', '-', strtolower(pathinfo($f, PATHINFO_FILENAME))), '-') . '.jpg'; }

function card_state($m, $pid) {
    $s = array('image' => rows($m, "SELECT image FROM oc_product WHERE product_id=$pid")[0]['image'], 'desc' => array());
    foreach (rows($m, "SELECT language_id, description FROM oc_product_description WHERE product_id=$pid ORDER BY language_id") as $r) $s['desc'][$r['language_id']] = $r['description'];
    $s['attrs'] = rows($m, "SELECT attribute_id, language_id, text FROM oc_product_attribute WHERE product_id=$pid ORDER BY attribute_id, language_id");
    $s['images'] = rows($m, "SELECT product_image_id, image, sort_order FROM oc_product_image WHERE product_id=$pid ORDER BY product_image_id");
    return $s;
}

$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : '';
$m = db_connect(need($o, 'config'), $cmd === 'plan');
$img_root = dirname(need($o, 'config')) . '/image/';

if ($cmd === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal');
    q($m, 'START TRANSACTION');
    foreach ($J as $pid => $s) {
        $pid = (int)$pid;
        q($m, "UPDATE oc_product SET image=" . e($m, $s['image']) . " WHERE product_id=$pid");
        foreach ($s['desc'] as $l => $d) q($m, "UPDATE oc_product_description SET description=" . e($m, $d) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid"); q($m, "DELETE FROM oc_product_image WHERE product_id=$pid");
        foreach ($s['attrs'] as $r) q($m, "INSERT INTO oc_product_attribute SET product_id=$pid, attribute_id=" . (int)$r['attribute_id'] . ", language_id=" . (int)$r['language_id'] . ", text=" . e($m, $r['text']));
        foreach ($s['images'] as $r) q($m, "INSERT INTO oc_product_image SET product_image_id=" . (int)$r['product_image_id'] . ", product_id=$pid, image=" . e($m, $r['image']) . ", sort_order=" . (int)$r['sort_order']);
    }
    q($m, 'COMMIT'); say('rolled back ' . count($J) . ' cards'); exit;
}

$dir = need($o, 'save'); 
if ($cmd === 'plan') {
    $B = array(2 => tsv_map(__DIR__ . '/blocks_ru.tsv'), 3 => tsv_map(__DIR__ . '/blocks_uk.tsv'));
    $IM = array(); foreach (array_slice(file(__DIR__ . '/images.tsv', FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); $IM[$c[1]][$c[0]] = $c[2]; }
    $idx = attr_index($m); $plan = array(); $newa = array(); $n = array('add' => 0, 'change' => 0, 'same' => 0, 'desc' => 0, 'main' => 0, 'extra' => 0, 'empty photo rows' => 0);
    $chg = array();
    foreach (array_slice(file(__DIR__ . '/facts.tsv', FILE_IGNORE_NEW_LINES), 1) as $l) {
        $f = array_combine(array('pid', 'alloy', 'flux', 'pct', 'd_mm', 'grams', 'pack', 'name'), array_pad(explode("\t", $l), 8, ''));
        $pid = (int)$f['pid']; $st = card_state($m, $pid); $t = card_target($f, $B);
        $cur = array(); foreach ($st['attrs'] as $r) $cur[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']);
        $ops = array();
        foreach ($t['attrs'] as $a) {
            $row = array('name_ru' => $a[0], 'name_uk' => $a[1], 'text_ru' => $a[2], 'text_uk' => $a[3]);
            if ($w = attr_row_defect($row)) fail("$pid $a[0]: $w");
            $key = attr_pair_key($a[0], $a[1]); $ids = isset($idx['pair'][$key]) ? $idx['pair'][$key] : array();
            $have = array_values(array_intersect($ids, array_keys($cur)));
            $aid = $have ? $have[0] : ($ids ? $ids[0] : 0);
            if (!$aid) $newa[$key] = array($a[0], $a[1]);
            $old = isset($cur[$aid]) ? $cur[$aid] : null;
            $num = function ($s) { return is_numeric(str_replace(',', '.', $s)) ? (float)str_replace(',', '.', $s) : null; };
            if ($old && isset($old[2], $old[3]) && ($old[2] === $a[2] && $old[3] === $a[3] || $num($a[2]) !== null && $num($old[2]) === $num($a[2]) && $num($old[3]) === $num($a[3]))) { $n['same']++; continue; }
            $n[$old ? 'change' : 'add']++;
            if ($old) { $k = "$a[0]: " . (isset($old[2]) ? $old[2] : '-') . " -> $a[2]"; $chg[$k][] = $pid; }
            $ops[] = array('aid' => $aid, 'key' => $key, 'ru' => $a[2], 'uk' => $a[3], 'name' => $a[0]);
        }
        $im = isset($IM[$pid]) ? $IM[$pid] : array(); $main = isset($im['main']) ? $im['main'] : ''; $extra = array();
        if (isset($im['extra'])) $extra[] = $im['extra'];
        if ($r = range_photo($f)) if ($r !== $main) $extra[] = $r;
        $empty = array(); $have = array($st['image']);
        foreach ($st['images'] as $r) if (trim($r['image']) === '') $empty[] = (int)$r['product_image_id']; else $have[] = $r['image'];
        $extra = array_values(array_filter($extra, function ($x) use ($have) { return !in_array(photo_name($x), $have, true); }));
        if ($main && $st['image'] === photo_name($main)) $main = '';
        $desc = array();
        if ($t['desc']) foreach (array(2, 3) as $l2) if (!isset($st['desc'][$l2])) fail("$pid lang $l2 missing"); elseif (html_entity_decode($st['desc'][$l2], ENT_QUOTES, 'UTF-8') !== $t['desc'][$l2]) $desc[$l2] = $t['desc'][$l2];
        $n['desc'] += count($desc) ? 1 : 0; $n['main'] += $main ? 1 : 0; $n['extra'] += count($extra); $n['empty photo rows'] += count($empty);
        $plan[$pid] = array('before' => $st, 'desc' => $desc, 'attrs' => $ops, 'main' => $main, 'keep_old_main' => $pid === 2492, 'extra' => $extra, 'empty' => $empty, 'drop_extra' => $pid === 7806918);
    }
    file_put_contents("$dir/plan.json", json_encode(array('db' => $m->db_name, 'new_attrs' => $newa, 'cards' => $plan), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
    say("$m->db_name: cards " . count($plan) . ' ' . json_encode($n)); foreach ($newa as $a) say("new attribute: $a[0] / $a[1]");
    foreach ($chg as $k => $v) say('  ' . $k . '  x' . count($v) . (count($v) < 6 ? ' ' . implode(',', $v) : '')); exit;
}

if ($cmd !== 'apply') fail('plan | apply | rollback');
$PL = json_decode(file_get_contents("$dir/plan.json"), true); if (!$PL || $PL['db'] !== $m->db_name) fail('plan.json is not for this DB');
// photos first: files alone change nothing on the site
$files = array(); foreach ($PL['cards'] as $c) foreach (array_merge(array($c['main']), $c['extra']) as $x) if ($x !== '') $files[$x] = photo_name($x);
if (!is_dir($img_root . CY_DIR)) mkdir($img_root . CY_DIR, 0755, true);
foreach ($files as $src => $dst) {
    if (is_file($img_root . $dst)) continue;
    exec('convert ' . escapeshellarg("$dir/img/$src") . ' -background white -flatten -strip -quality 88 ' . escapeshellarg($img_root . $dst) . ' 2>&1', $out, $rc);
    if ($rc || !@getimagesize($img_root . $dst)) fail("photo $src: " . implode(' ', $out));
}
q($m, 'START TRANSACTION');
try {
    $before = array();
    foreach ($PL['cards'] as $pid => $c) { $s = card_state($m, (int)$pid); if ($s != $c['before']) throw new RuntimeException("card $pid changed after the plan"); $before[$pid] = $s; }
    $jf = "$dir/before_" . $m->db_name . '_' . date('Ymd_His') . '.json';
    if (!file_put_contents($jf, json_encode($before, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    $new = array(); foreach ($PL['new_attrs'] as $k => $a) $new[$k] = attr_create($m, $a[0], $a[1]);
    $n = 0;
    foreach ($PL['cards'] as $pid => $c) {
        $pid = (int)$pid;
        foreach ($c['desc'] as $l => $h) q($m, "UPDATE oc_product_description SET description=" . e($m, oc($h)) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        foreach ($c['attrs'] as $a) {
            $aid = $a['aid'] ?: $new[$a['key']];
            q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid AND language_id IN (2,3)");
            attr_write_row($m, $pid, $aid, $a['ru'], $a['uk']); $n++;
        }
        if ($c['empty']) q($m, "DELETE FROM oc_product_image WHERE product_id=$pid AND product_image_id IN (" . implode(',', $c['empty']) . ")");
        if ($c['drop_extra']) q($m, "DELETE FROM oc_product_image WHERE product_id=$pid");
        $add = $c['extra']; $so = 0; foreach ($c['before']['images'] as $r) $so = max($so, (int)$r['sort_order']);
        if ($c['main']) { q($m, "UPDATE oc_product SET image=" . e($m, photo_name($c['main'])) . " WHERE product_id=$pid"); }
        foreach ($add as $x) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, photo_name($x)) . ", sort_order=" . (++$so));
        if ($c['keep_old_main'] && $c['main']) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, $c['before']['image']) . ", sort_order=" . (++$so));
    }
    verify_import_attrs($m, array_keys($PL['cards']));
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say("$m->db_name: " . count($PL['cards']) . " cards, $n attribute rows, " . count($files) . " photos, journal $jf");
