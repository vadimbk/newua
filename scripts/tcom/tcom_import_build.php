<?php
/**
 * Build the import payload for new Technocom cards (upc EMT-<code>). Reads both DBs read-only, writes files only.
 * The payload is applied by scripts/masterclub/mc_import_new.php (apply / rollback / sync-files), which is payload-driven.
 *
 * Inputs: --list=<json: code -> {cat, brand ("" = none), ru, uk}>; --attrs=<attrs_new.json of tcom_attrs_build.py>;
 *         --desc=<desc_data.json of tcom_desc_merge.py>; --photos=<json: code -> [local file or "catalog/..." path already on the site]>;
 *         --prices=<tcom.tsv: code, group, name, usd, unit>; --stock=<stock.tsv>; --extra=<json: code -> [[ru name, uk name, ru, uk], ...]> (optional).
 * Price (Vadym 2026-12-20): price list USD x1.5, x1.4 above 30 USD, never below 30 x 1.5 there; rounded up to 0.01 USD.
 * Cards follow our existing EMT cards: model empty, next internal sku, stock status 5, subtract 0, one category.
 * Status 0 when a card has no photo or no description.
 *
 * Run: /usr/local/lsws/lsphp74/bin/php scripts/tcom/tcom_import_build.php build --list=... --attrs=... --desc=... --photos=... --prices=... --stock=...
 *      --dev-config=html/config.php --prod-config=/var/www/radio-shop.com.ua/html/config.php --root=html --out=<dir>
 */
require_once __DIR__ . '/../lib/import_common.php';
require_once __DIR__ . '/../lib/attr_common.php';
error_reporting(E_ALL);
mb_internal_encoding('UTF-8');
const LANG_RU = 2, LANG_UK = 3, IMG_DIR = 'catalog/product/Tcom/2026/';
require dirname(__DIR__, 2) . '/html/system/library/seo_url_generator/translit/ukr.php';
require dirname(__DIR__, 2) . '/html/system/library/seo_url_generator/translit/rus.php';

function slug($name, $fn) { return trim(preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($fn(oc_plain($name)))), '-'); }
function price_usd($usd) { return ceil(($usd > 30 ? max($usd * 1.4, 45) : $usd * 1.5) * 100 - 1e-6) / 100; }
function json_file($f) { $j = json_decode((string)@file_get_contents($f), true); if (!is_array($j)) fail("bad json $f"); return $j; }
function tsv_map($f) {
    $o = array();
    foreach (file($f, FILE_IGNORE_NEW_LINES) as $l) { $r = explode("\t", $l); $o[$r[0]] = $r; }
    return $o;
}
function text_problems($s) {
    $bad = array();
    if (preg_match('/[\x{00AB}\x{00BB}\x{201C}\x{201D}\x{201E}\x{2013}\x{2014}\x{2026}]/u', $s)) $bad[] = 'typographic punctuation';
    if (preg_match('#https?://|www\.|cables\.kiev|tcom-group#i', $s)) $bad[] = 'link or supplier site';
    if (preg_match('/<(?!\/?(p|ul|li)\b)[^>]*>/i', $s)) $bad[] = 'tag not allowed';
    return $bad;
}
/** Save as a plain JPEG without metadata; returns the path relative to image/. */
function put_photo($src, $code, $n, $root, &$files) {
    if (strpos($src, 'catalog/') === 0) {
        if (!is_file("$root/image/$src")) fail("$code: no $src on the site");
        return $src;
    }
    $im = @imagecreatefromstring((string)@file_get_contents($src));
    if (!$im) fail("$code: cannot read $src");
    $w = imagesx($im); $h = imagesy($im);
    $dst = imagecreatetruecolor($w, $h);
    imagefill($dst, 0, 0, imagecolorallocate($dst, 255, 255, 255));
    imagecopy($dst, $im, 0, 0, 0, 0, $w, $h);
    ob_start(); imagejpeg($dst, null, 92); $blob = ob_get_clean();
    $rel = IMG_DIR . strtolower(preg_replace('/[^A-Za-z0-9]+/', '-', $code)) . ($n ? "_$n" : '') . '.jpg';
    $abs = "$root/image/$rel";
    if (!is_dir(dirname($abs)) && !mkdir(dirname($abs), 0755, true)) fail('mkdir ' . dirname($abs));
    if (file_put_contents("$abs.tmp", $blob) !== strlen($blob) || !rename("$abs.tmp", $abs)) fail("write $abs");
    $files[$rel] = md5($blob);
    return $rel;
}

$o = opts();
if ($o["_cmd"] !== "build") fail("usage: build --list=... (see the header)");
$list = json_file(need($o, 'list'));
$attrs = array(); foreach (json_file(need($o, 'attrs')) as $x) $attrs[substr($x['upc'], 4)] = $x['attrs'];
$desc = array(); foreach (json_file(need($o, 'desc')) as $x) if (!empty($x['desc'])) $desc[substr($x['upc'], 4)] = $x['desc'];
$photos = json_file(need($o, 'photos'));
$extra = isset($o['extra']) ? json_file($o['extra']) : array();
$prices = tsv_map(need($o, 'prices'));
$stock = tsv_map(need($o, 'stock'));
$root = rtrim(need($o, 'root'), '/');
$out = rtrim(need($o, 'out'), '/');
if (!is_dir($out) && !mkdir($out, 0775, true)) fail("mkdir $out");
$dev = db_connect(need($o, 'dev-config'), true);
$prod = db_connect(need($o, 'prod-config'), true);

$taken = array(); $linked = array(); $cats = array(); $manuf = array(); $sku = 0; $id = 0;
foreach (array($prod, $dev) as $m) {
    foreach (rows($m, 'SELECT keyword FROM oc_seo_url') as $r) $taken[mb_strtolower($r['keyword'])] = true;
    foreach (rows($m, "SELECT upc FROM oc_product WHERE upc LIKE '%EMT%'") as $r)
        foreach (preg_split('/[;\s]+|,\s+/', trim($r['upc'])) as $t)                    // codes may hold a comma: "16-0201,5RD"
            if (preg_match('/EMT-(.+)$/i', $t, $mm)) $linked[mb_strtoupper(rtrim($mm[1], ','))] = true;
    foreach (rows($m, 'SELECT d.category_id, d.language_id, d.name, c.status FROM oc_category_description d JOIN oc_category c USING(category_id)') as $r)
        $cats[$m->db_name][$r['category_id']][$r['language_id']] = array(oc_plain($r['name']), (int)$r['status']);
    foreach (rows($m, 'SELECT manufacturer_id, name FROM oc_manufacturer') as $r) $manuf[$m->db_name][mb_strtolower(trim(oc_plain($r['name'])))] = (int)$r['manufacturer_id'];
    $x = rows($m, "SELECT MAX(CAST(sku AS UNSIGNED)) s FROM oc_product WHERE sku REGEXP '^[0-9]+$' AND CAST(sku AS UNSIGNED) < 100000")[0];
    $sku = max($sku, (int)$x['s']);
    $id = max($id, (int)rows($m, 'SELECT MAX(product_id) i FROM oc_product')[0]['i']);
}
$names = array();                                                                       // attribute ids of attr_map.tsv are ls ids
foreach (rows($dev, 'SELECT attribute_id, language_id, name FROM oc_attribute_description') as $r) $names[$r['attribute_id']][$r['language_id']] = oc_plain($r['name']);

$products = array(); $files = array(); $errors = array();
$preview = array(array('product_id', 'code', 'sku', 'status', 'qty', 'usd', 'price', 'uah', 'category', 'brand', 'photos', 'attrs', 'name_ru'));
foreach ($list as $code => $c) {
    $code = (string)$code;
    $err = function ($s) use (&$errors, $code) { $errors[] = "$code: $s"; };
    if (isset($linked[mb_strtoupper($code)])) { $err('already on a site'); continue; }
    $latin = strtr($code, array("\u{0410}" => 'A', "\u{0412}" => 'B', "\u{0421}" => 'C'));          // the site spells some codes with Cyrillic letters
    $usd = isset($prices[$code]) ? (float)$prices[$code][3] : (isset($prices[$latin]) ? (float)$prices[$latin][3] : 0);
    if ($usd <= 0) { $err('no price'); continue; }
    if (!isset($stock[$code])) { $err('no stock row'); continue; }
    $cid = (int)$c['cat'];
    foreach (array($prod, $dev) as $m) if (empty($cats[$m->db_name][$cid][LANG_RU][1])) $err("category $cid missing or disabled on {$m->db_name}");
    $b = mb_strtolower($c['brand']);
    $mid = isset($manuf[$dev->db_name][$b]) ? $manuf[$dev->db_name][$b] : 0;
    if ($b !== '' && (!$mid || !isset($manuf[$prod->db_name][$b]) || $manuf[$prod->db_name][$b] !== $mid)) $err("manufacturer {$c['brand']} missing or different");
    $d = isset($desc[$code]) ? $desc[$code] : array('2' => '', '3' => '');
    foreach (array($c['ru'], $c['uk'], $d['2'], $d['3']) as $t) foreach (text_problems($t) as $x) $err($x);
    if (preg_match('/[\x{0456}\x{0457}\x{0454}\x{0491}]/u', $c['ru'] . strip_tags($d['2']))) $err('Ukrainian letters in the RU text');
    if (preg_match('/[\x{044b}\x{044d}\x{044a}\x{0451}]/u', $c['uk'] . strip_tags($d['3']))) $err('Russian letters in the UK text');
    $a = array();
    foreach (isset($attrs[$code]) ? $attrs[$code] : array() as $x) {
        $n = strpos((string)$x[0], 'new:') === 0 ? explode('|', substr($x[0], 4)) : array($names[$x[0]][LANG_RU], $names[$x[0]][LANG_UK]);
        $a[] = array('name_ru' => $n[0], 'name_uk' => $n[1], 'text_ru' => $x[1], 'text_uk' => $x[2]);
    }
    foreach (isset($extra[$code]) ? $extra[$code] : array() as $x) $a[] = array('name_ru' => $x[0], 'name_uk' => $x[1], 'text_ru' => $x[2], 'text_uk' => $x[3]);
    foreach ($a as $x) if ($why = attr_row_defect($x)) $err("attribute {$x['name_ru']}: $why");
    $g = array();
    foreach (array_values(isset($photos[$code]) ? $photos[$code] : array()) as $n => $src) $g[] = put_photo($src, $code, $n, $root, $files);
    $kw = array();
    foreach (array('ru' => 'sug_translit_rus', 'uk' => 'sug_translit_ukr') as $l => $fn) {
        $base = mb_substr(slug($c[$l], $fn), 0, 240); $k = $base; $i = 2;
        while (isset($taken[$k])) $k = $base . '-' . $i++;
        $taken[$k] = true; $kw[$l] = $k;
    }
    $count = count($g);
    $image = $g ? array_shift($g) : '';
    $p = array('product_id' => ++$id, 'code' => $code, 'upc' => "EMT-$code", 'sku' => (string)++$sku, 'quantity' => max(0, (int)$stock[$code][3]),
        'price' => price_usd($usd), 'manufacturer_id' => $mid, 'status' => $image !== '' && $d['2'] !== '' && $d['3'] !== '' ? 1 : 0, 'image' => $image, 'gallery' => $g,
        'category_id' => $cid, 'category_ru' => $cats[$dev->db_name][$cid][LANG_RU][0], 'category_uk' => $cats[$dev->db_name][$cid][LANG_UK][0],
        'name_ru' => $c['ru'], 'name_uk' => $c['uk'], 'description_ru' => htmlspecialchars($d['2'], ENT_COMPAT, 'UTF-8'),
        'description_uk' => htmlspecialchars($d['3'], ENT_COMPAT, 'UTF-8'), 'keyword_ru' => $kw['ru'], 'keyword_uk' => $kw['uk'], 'attributes' => $a);
    $products[] = $p;
    $preview[] = array($p['product_id'], $code, $p['sku'], $p['status'], $p['quantity'], $usd, $p['price'], round($p['price'] * 45, 2), $p['category_ru'], $c['brand'], $count, count($a), $c['ru']);
}
file_put_contents("$out/payload.json", json_encode(array('built' => date('c'), 'products' => $products), JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE));
file_put_contents("$out/files.json", json_encode($files, JSON_PRETTY_PRINT));
file_put_contents("$out/preview.tsv", implode("\n", array_map(function ($r) { return implode("\t", $r); }, $preview)) . "\n");
say('products ' . count($products) . ', new photo files ' . count($files) . ', errors ' . count($errors));
foreach ($errors as $e) say("  ERROR $e");
exit($errors ? 1 : 0);
