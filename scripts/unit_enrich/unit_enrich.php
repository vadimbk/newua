<?php
/**
 * Enrich the UNI-T cards (descriptions RU+UK, attributes, photos) with facts of the manufacturer's sites
 * meters.uni-trend.com, www.uni-trend.com and instruments.uni-trend.com (read 2026-12-21). lsphp74.
 *
 *   plan     --config=<config.php> --save=<dir>             - read only, writes plan_<db>.json, conflicts_<db>.tsv, prints a summary
 *   apply    --config=<config.php> --save=<dir>             - needs plan_<db>.json; stops when the cards changed since the plan
 *   rollback --config=<config.php> --journal=<before.json>  - put the old descriptions, attributes and photos back
 *
 * Input in <dir>: content.json (build.py: new or appended texts, attributes), photos_use.json (pid -> main, extra files of <dir>/img).
 * Next to the script: attr_names.tsv (names of the attributes of attr_map.tsv; matched by name pair, so ls and prod may differ in
 * ids), overrides.tsv (pid, RU attribute name, "keep" or "maker": decisions on conflicts, reviewed by hand).
 * A filled attribute is never overwritten without a line in overrides.tsv; empty ones are filled.
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w')); // lsphp has no STDERR
require_once __DIR__ . '/../lib/attr_common.php';
const UT_DIR = 'catalog/product/uni-t/';

function photo_name($f) { return UT_DIR . trim(preg_replace('/[^a-z0-9]+/', '-', strtolower(preg_replace('/^[0-9a-f]{8}_/', '', pathinfo($f, PATHINFO_FILENAME)))), '-') . '-' . substr($f, 0, 4) . '.jpg'; }
function nums_of($s) { preg_match_all('/\d+(?:[.,]\d+)?/', preg_replace('/(?<=\d) (?=\d{3}\b)/', '', $s), $m); return array_map(function ($x) { return (float)str_replace(',', '.', $x); }, $m[0]); }
/** the present value already says the same: every number of the maker's value is in it (also in the neighbour unit prefix) */
function agrees($old, $new, $mode) {
    if ($mode === 'yes' || $mode === 'yes_auto') return !preg_match('/^(нет|немає|ні|-|без)\b/ui', trim($old));
    $o = nums_of($old); $n = array_filter(nums_of($new)); if (!$n) return true;
    $hit = 0; foreach ($n as $x) foreach ($o as $y) foreach (array(1, 1000, .001, 10, .1) as $k) if (abs($x * $k - $y) <= 0.02 * max($y, .001)) { $hit++; break 2; }
    return $hit / count($n) >= .6;
}
/** attributes of every group by RU+UK name pair (attr_index() of the lib sees group 8 only), the most used first */
function index_all($m) {
    $i = array('pair' => array());
    foreach (rows($m, "SELECT r.attribute_id id, r.name ru, u.name uk, (SELECT COUNT(*) FROM oc_product_attribute pa WHERE pa.attribute_id=r.attribute_id) used FROM oc_attribute_description r
                       JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.language_id=2 ORDER BY used DESC, id") as $r) $i['pair'][attr_pair_key($r['ru'], $r['uk'])][] = (int)$r['id'];
    return $i;
}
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
    $N = array(); foreach (file(__DIR__ . '/attr_names.tsv', FILE_IGNORE_NEW_LINES) as $l) { $c = explode("\t", $l); $N[(int)$c[0]] = array($c[1], $c[2]); }
    $OV = array(); if (is_file(__DIR__ . '/overrides.tsv')) foreach (array_slice(file(__DIR__ . '/overrides.tsv', FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) >= 3) $OV[$c[0] . '|' . $c[1]] = $c[2]; }
    $IN = json_decode(file_get_contents("$dir/content.json"), true); $PH = is_file("$dir/photos_use.json") ? json_decode(file_get_contents("$dir/photos_use.json"), true) : array();
    $idx = index_all($m); $plan = array(); $newa = array(); $conf = array(); $n = array('accuracy added' => 0, 'add' => 0, 'same' => 0, 'change' => 0, 'conflict' => 0, 'replace' => 0, 'append' => 0, 'main' => 0, 'extra' => 0, 'empty photo rows' => 0);
    foreach (array_unique(array_merge(array_keys($IN), array_keys($PH))) as $pid) {
        $c = isset($IN[$pid]) ? $IN[$pid] : array('attrs' => array()); $pid = (int)$pid; $st = card_state($m, $pid);
        $cur = array(); foreach ($st['attrs'] as $r) $cur[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']);
        $ops = array(); $rows = $c['attrs']; if ($rows) $rows[] = array('NEW:Страна регистрации бренда|Країна реєстрації бренду', 'Китай', 'Китай', 'yes');
        foreach ($rows as $a) {
            list($ids, $ru, $uk, $mode) = $a; $ru = trim($ru); $uk = trim($uk); // no angle brackets in attributes
            $ru = str_replace(array('<', '>'), array('менее ', 'более '), $ru); $uk = str_replace(array('<', '>'), array('менше ', 'понад '), $uk); $ru = preg_replace('/\s+/u', ' ', $ru); $uk = preg_replace('/\s+/u', ' ', $uk); $pairs = array();
            if (strpos($ids, 'NEW:') === 0) $pairs[] = explode('|', substr($ids, 4)); else foreach (explode(',', $ids) as $i) $pairs[] = $N[(int)$i];
            $have = 0; $def = 0; $hname = '';
            foreach ($pairs as $k => $p) { $key = attr_pair_key($p[0], $p[1]); $l = isset($idx['pair'][$key]) ? $idx['pair'][$key] : array(); if (!$k && $l) $def = $l[0];
                foreach ($l as $i) if (!$have && isset($cur[$i])) { $have = $i; $hname = $p[0]; } }
            if ($w = attr_row_defect(array('name_ru' => $pairs[0][0], 'name_uk' => $pairs[0][1], 'text_ru' => $ru, 'text_uk' => $uk))) if (strpos($w, 'markup') === false) fail("$pid {$pairs[0][0]}: $w: $ru | $uk");
            if ($have) {
                $old = isset($cur[$have][2]) ? $cur[$have][2] : ''; $d = isset($OV["$pid|$hname"]) ? $OV["$pid|$hname"] : '';
                // the range is the same and the card has no accuracy yet: keep the present ranges, add the maker's accuracy
                if ($d === '' && $mode === 'value' && preg_match('/^([^;±]+); (±[^;]+)$/u', $ru, $q) && strpos($old, '±') === false && nums_of($old) && agrees($old, $q[1], $mode) && isset($cur[$have][3])) {
                    $n['accuracy added']++; $ops[] = array('aid' => $have, 'key' => '', 'ru' => trim($old, ' ;.') . '; ' . $q[2], 'uk' => trim($cur[$have][3], ' ;.') . '; ' . $q[2], 'name' => $hname, 'old' => $old); continue; }
                if ($d === 'keep' || $d === '' && agrees($old, preg_replace('/; ±[^;]+/u', '', $ru), $mode)) { $n['same']++; continue; }
                // "yes" in place of a value, or a present value fully contained in the maker's one: the maker's value is richer
                if ($d === '' && $mode === 'value' && (preg_match('/^(есть|\+|да|є)$/ui', trim($old)) || nums_of($old) && !array_diff(array_map('strval', nums_of($old)), array_map('strval', nums_of($ru))) && preg_match('/^до /u', $ru) === 0)) $d = 'maker';
                if ($d !== 'maker') { $n['conflict']++; $conf[] = implode("\t", array($pid, $c['model'], $hname, $old, $ru, $c['page'])); continue; }
                if (preg_match('/, (г|мм|кг|Вт)$/u', $hname)) { $ru = preg_replace('/ (г|мм|кг|Вт)$/u', '', $ru); $uk = preg_replace('/ (г|мм|кг|Вт)$/u', '', $uk); }
                $n['change']++; $ops[] = array('aid' => $have, 'key' => '', 'ru' => $ru, 'uk' => $uk, 'name' => $hname, 'old' => $old);
            } else {
                $key = attr_pair_key($pairs[0][0], $pairs[0][1]); if (!$def) $newa[$key] = $pairs[0]; $name = $pairs[0][0];
                if ($mode === 'weight') { // "Вес, г" holds the number of grams
                    if (preg_match('/^([\d,]+) кг$/u', $ru, $q)) $ru = $uk = str_replace('.', ',', (string)round((float)str_replace(',', '.', $q[1]) * 1000)); else $ru = $uk = preg_replace('/ г$/u', '', $ru); }
                $n['add']++; $ops[] = array('aid' => $def, 'key' => $key, 'ru' => $ru, 'uk' => $uk, 'name' => $name);
            }
        }
        $desc = array();
        foreach (array(2, 3) as $l) { if (!isset($st['desc'][$l])) fail("$pid lang $l missing"); $old = html_entity_decode($st['desc'][$l], ENT_QUOTES, 'UTF-8');
            if (isset($c['desc'])) $new = $c['desc'][$l]; else { $new = $old;
                if (isset($c['edit'])) $new = $c['edit'][$l]; // the present text (cards_ls.json) with a weight or size corrected in place
                if (isset($c['append']) && strpos($new, $c['append'][$l]) === false) $new = rtrim($new) . "\n" . $c['append'][$l]; }
            if ($new !== $old) $desc[$l] = $new; }
        $ph = isset($PH[$pid]) ? $PH[$pid] : array('main' => '', 'extra' => array()); $empty = array(); $have = array($st['image']);
        foreach ($st['images'] as $r) if (trim($r['image']) === '') $empty[] = (int)$r['product_image_id']; else $have[] = $r['image'];
        $extra = array_values(array_filter($ph['extra'], function ($x) use ($have) { return !in_array(photo_name($x), $have, true); })); $main = $ph['main'];
        if ($main && in_array(photo_name($main), $have, true)) $main = '';
        if ($desc) $n[isset($c['desc']) ? 'replace' : 'append']++; $n['main'] += $main ? 1 : 0; $n['extra'] += count($extra); $n['empty photo rows'] += count($empty);
        if ($ops || $desc || $main || $extra || $empty) $plan[$pid] = array('before' => $st, 'desc' => $desc, 'attrs' => $ops, 'main' => $main, 'keep_old_main' => !empty($ph['keep_old_main']), 'extra' => $extra, 'empty' => $empty);
    }
    $ids = array(); foreach ($N as $p) { $key = attr_pair_key($p[0], $p[1]); if (isset($idx['pair'][$key]) && !isset($ids[$p[0]])) $ids[$p[0]] = $idx['pair'][$key][0]; }
    $states = array(); foreach (rows($m, "SELECT p.product_id FROM oc_product p JOIN oc_manufacturer x ON x.manufacturer_id=p.manufacturer_id WHERE x.name='UNI-T'") as $r) $states[$r['product_id']] = card_state($m, (int)$r['product_id']);
    file_put_contents("$dir/plan_{$m->db_name}.json", json_encode(array('db' => $m->db_name, 'new_attrs' => $newa, 'ids' => $ids, 'states' => $states, 'cards' => $plan), JSON_UNESCAPED_UNICODE));
    file_put_contents("$dir/conflicts_{$m->db_name}.tsv", implode("\n", $conf) . "\n");
    say("$m->db_name: cards " . count($plan) . ' ' . json_encode($n)); foreach ($newa as $a) say("new attribute: $a[0] / $a[1]"); exit;
}

if ($cmd !== 'apply') fail('plan | apply | rollback');
$PL = json_decode(file_get_contents("$dir/plan_{$m->db_name}.json"), true); if (!$PL || $PL['db'] !== $m->db_name) fail('no plan for this DB');
// photos first: files alone change nothing on the site
$files = array(); foreach ($PL['cards'] as $c) foreach (array_merge(array($c['main']), $c['extra']) as $x) if ($x !== '') $files[$x] = photo_name($x);
if (!is_dir($img_root . UT_DIR)) mkdir($img_root . UT_DIR, 0755, true);
foreach ($files as $src => $dst) {
    if (is_file($img_root . $dst)) continue;
    exec('convert ' . escapeshellarg("$dir/img/$src") . ' -background white -flatten -strip -resize "1600x1600>" -quality 88 ' . escapeshellarg($img_root . $dst) . ' 2>&1', $out, $rc);
    if ($rc || !@getimagesize($img_root . $dst)) fail("photo $src: " . implode(' ', $out));
}
q($m, 'START TRANSACTION');
try {
    $before = array();
    foreach ($PL['cards'] as $pid => $c) { $s = card_state($m, (int)$pid); if ($s != $c['before']) throw new RuntimeException("card $pid changed after the plan"); $before[$pid] = $s; }
    $jf = "$dir/before_" . $m->db_name . '_' . date('Ymd_His') . '.json';
    if (!file_put_contents($jf, json_encode($before, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    $new = array(); foreach ($PL['new_attrs'] as $k => $a) $new[$k] = attr_create($m, $a[0], $a[1]);
    $n = 0; $nd = 0;
    foreach ($PL['cards'] as $pid => $c) {
        $pid = (int)$pid;
        foreach ($c['desc'] as $l => $h) q($m, "UPDATE oc_product_description SET description=" . e($m, oc($h)) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        foreach (isset($c['del']) ? $c['del'] : array() as $a) { q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=" . (int)$a['aid']); $nd++; }
        foreach ($c['attrs'] as $a) {
            $aid = $a['aid'] ?: $new[$a['key']];
            q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid AND language_id IN (2,3)");
            attr_write_row($m, $pid, $aid, $a['ru'], $a['uk']); $n++;
        }
        if ($c['empty']) q($m, "DELETE FROM oc_product_image WHERE product_id=$pid AND product_image_id IN (" . implode(',', $c['empty']) . ")");
        $so = 0; foreach ($c['before']['images'] as $r) $so = max($so, (int)$r['sort_order']);
        if ($c['main']) q($m, "UPDATE oc_product SET image=" . e($m, photo_name($c['main'])) . " WHERE product_id=$pid");
        foreach ($c['extra'] as $x) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, photo_name($x)) . ", sort_order=" . (++$so));
        if ($c['keep_old_main'] && $c['main']) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, $c['before']['image']) . ", sort_order=" . (++$so));
    }
    $bad = array(); foreach (rows($m, "SELECT product_id, attribute_id, SUM(language_id=2 AND TRIM(text)<>'') r, SUM(language_id=3 AND TRIM(text)<>'') u FROM oc_product_attribute WHERE product_id IN (" . implode(',', array_map('intval', array_keys($PL['cards']))) . ") AND language_id IN (2,3) GROUP BY product_id, attribute_id HAVING r<>1 OR u<>1") as $r) $bad[$r['product_id'] . '/' . $r['attribute_id']] = 1;
    foreach ($PL['cards'] as $pid => $c) foreach ($c['attrs'] as $a) if (isset($bad["$pid/" . ($a['aid'] ?: $new[$a['key']])])) throw new RuntimeException("card $pid $a[name]: one language only");
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say("$m->db_name: " . count($PL['cards']) . " cards, $n attribute rows, $nd duplicate attributes deleted, " . count($files) . " photos, journal $jf");
