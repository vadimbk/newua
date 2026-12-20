<?php
/**
 * Import new Masterclub products (upc MC<code>) - the 2026-12-19 run for the tab "Equipment and chemistry".
 *
 * Which products: an explicit list (code, category_id) checked by hand against both catalogs
 * (save/masterclub/import/final_list_cat.tsv). Content per product: save/masterclub/import/content/<code>.json
 * (names, descriptions, attributes in ru and uk, brand, sources) written from the manufacturer and Masterclub pages.
 * Pictures: mc500.xml <picture> urls. Stock: mc500.xml. Price: Vadym's table on the Ts2000 purchase price (USD) of
 * price2000.xls, in UAH via the XML USD rate, rounded up to whole UAH, stored in USD (site rate 45):
 *   Ts2000 < 0.5 x2.0, < 1 x1.9, < 3 x1.7, < 10 x1.6, < 30 x1.5, >= 30 x1.45,
 *   never below the top price of the previous group (bound x previous coefficient).
 *
 * Conventions of the existing MC cards: model empty, sku = next internal number (< 100000), stock_status 5,
 * subtract 0, minimum 1, one category, store 0, layout 0, cost_price 0, photos catalog/masterclub/NewFolder/<file>,
 * attributes in group 8, no special price. Status 0 when a card has no photo or no description.
 *
 * Commands (/usr/local/lsws/lsphp74/bin/php):
 *   build      --list=<tsv code,category_id> --content=<dir> --base=save/masterclub --prod-config=<cfg> --dev-config=<cfg>
 *              --root=<site root for images> --out=<dir> --id-start=<product_id> [--no-images] [--allow-linked=<code,...>]
 *              Reads both DBs read-only, downloads pictures into --root, writes payload.json, files.json, preview.tsv,
 *              warnings.txt. No DB writes.
 *   sync-files --manifest=<files.json> --from=<root> --to=<root> --created-log=<file> [--dry-run]
 *   remove-files --created-log=<file> --root=<root> [--dry-run]
 *   apply      --config=<cfg> --payload=<json> --journal=<json> [--dry-run]
 *   rollback   --config=<cfg> --journal=<json> [--dry-run]
 */
require_once __DIR__ . '/../lib/import_common.php';
require_once __DIR__ . '/../lib/attr_common.php';

error_reporting(E_ALL);
mb_internal_encoding('UTF-8');

define('UPC_PREFIX', 'MC');
define('SITE_RATE', 45.0);
define('LANG_UK', 3);
define('LANG_RU', 2);
define('STOCK_STATUS_ID', 5);
define('IMG_DIR', 'catalog/masterclub/NewFolder/');
const PRICE_BANDS = array(array(0.5, 2.0), array(1, 1.9), array(3, 1.7), array(10, 1.6), array(30, 1.5), array(INF, 1.45));

$TRANSLIT_DIR = dirname(__DIR__, 2) . '/html/system/library/seo_url_generator/translit/';
require $TRANSLIT_DIR . 'ukr.php';
require $TRANSLIT_DIR . 'rus.php';

function cut($s, $n) { return mb_substr($s, 0, $n); }
function slug($name, $fn) {
    $s = $fn(html_entity_decode($name, ENT_QUOTES, 'UTF-8'));
    return trim(preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($s)), '-');
}
function meta_title($name, $lang) {
    return cut($lang == LANG_UK ? "$name - \u{043a}\u{0443}\u{043f}\u{0438}\u{0442}\u{0438} \u{0437}\u{0430} \u{043d}\u{0430}\u{0439}\u{043d}\u{0438}\u{0436}\u{0447}\u{0438}\u{043c}\u{0438} \u{0446}\u{0456}\u{043d}\u{0430}\u{043c}\u{0438} \u{0432} \u{0423}\u{043a}\u{0440}\u{0430}\u{0457}\u{043d}\u{0456}" : "$name - \u{043a}\u{0443}\u{043f}\u{0438}\u{0442}\u{044c} \u{043f}\u{043e} \u{0441}\u{0430}\u{043c}\u{044b}\u{043c} \u{043d}\u{0438}\u{0437}\u{043a}\u{0438}\u{043c} \u{0446}\u{0435}\u{043d}\u{0430}\u{043c} \u{0432} \u{0423}\u{043a}\u{0440}\u{0430}\u{0438}\u{043d}\u{0435}", 255);
}
function meta_description($name, $category, $lang) {
    return cut($lang == LANG_UK
        ? "$name \u{043a}\u{0443}\u{043f}\u{0438}\u{0442}\u{0438} \u{0437}\u{0430} \u{043d}\u{0430}\u{0439}\u{043a}\u{0440}\u{0430}\u{0449}\u{043e}\u{044e} \u{0446}\u{0456}\u{043d}\u{043e}\u{044e}. $category. \u{2708} \u{0414}\u{043e}\u{0441}\u{0442}\u{0430}\u{0432}\u{043a}\u{0430} \u{043f}\u{043e} \u{041a}\u{0438}\u{0454}\u{0432}\u{0443} \u{0442}\u{0430} \u{0423}\u{043a}\u{0440}\u{0430}\u{0457}\u{043d}\u{0456}. \u{0413}\u{0430}\u{0440}\u{0430}\u{043d}\u{0442}\u{0456}\u{044f}"
        : "$name \u{043a}\u{0443}\u{043f}\u{0438}\u{0442}\u{044c} \u{043f}\u{043e} \u{043b}\u{0443}\u{0447}\u{0448}\u{0435}\u{0439} \u{0446}\u{0435}\u{043d}\u{0435}. $category. \u{2708} \u{0414}\u{043e}\u{0441}\u{0442}\u{0430}\u{0432}\u{043a}\u{0430} \u{043f}\u{043e} \u{041a}\u{0438}\u{0435}\u{0432}\u{0443} \u{0438} \u{0423}\u{043a}\u{0440}\u{0430}\u{0438}\u{043d}\u{0435}. \u{0413}\u{0430}\u{0440}\u{0430}\u{043d}\u{0442}\u{0438}\u{044f}", 255);
}
function plain_len($html) { return mb_strlen(trim(strip_tags(html_entity_decode((string)$html, ENT_QUOTES, 'UTF-8')))); }

/** Site price in USD for a Ts2000 purchase price (USD) and the supplier USD rate. */
function mc_price_usd($p2000, $rate) {
    $prev_bound = 0; $prev_k = 0;
    foreach (PRICE_BANDS as $b) {
        list($bound, $k) = $b;
        if ($p2000 < $bound) {
            $usd = max($p2000 * $k, $prev_bound * $prev_k);
            $uah = ceil($usd * $rate - 1e-6);
            return ceil($uah / SITE_RATE * 10000 - 1e-6) / 10000;
        }
        $prev_bound = $bound; $prev_k = $k;
    }
    return 0;
}

/** Text problems that must never reach the site. */
function text_problems($s) {
    $bad = array();
    if (preg_match('/[\x{00AB}\x{00BB}\x{201C}\x{201D}\x{201E}\x{2014}\x{2026}]/u', $s)) $bad[] = 'typographic punctuation';
    if (preg_match('/master\s*club|\x{043c}\x{0430}\x{0441}\x{0442}\x{0435}\x{0440}\s*\x{043a}\x{043b}\x{0430}\x{0431}/iu', $s)) $bad[] = 'supplier name';
    if (preg_match('#https?://|www\.#i', $s)) $bad[] = 'link';
    if (preg_match('/<(?!\/?(p|ul|li|b)\b)[^>]*>/i', $s)) $bad[] = 'tag not allowed';
    if (preg_match('/claude|chatgpt|gemini/i', $s)) $bad[] = 'tool name';
    return $bad;
}

function load_tsv($file) {
    $fh = fopen($file, 'r');
    $head = fgetcsv($fh, 0, "\t", "\0");
    $out = array();
    while (($r = fgetcsv($fh, 0, "\t", "\0")) !== false) $out[] = array_combine($head, $r);
    fclose($fh);
    return $out;
}

function http_get($url) {
    $ch = curl_init($url);
    curl_setopt_array($ch, array(CURLOPT_RETURNTRANSFER => 1, CURLOPT_FOLLOWLOCATION => 1, CURLOPT_TIMEOUT => 60,
        CURLOPT_USERAGENT => 'Mozilla/5.0', CURLOPT_SSL_VERIFYPEER => false));
    $b = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    return ($b !== false && $code == 200) ? $b : null;
}

/** Re-encode to JPEG/PNG without metadata (supplier EXIF carries a third-party copyright tag). */
function clean_image($blob) {
    $i = @getimagesizefromstring($blob);
    if ($i === false || !in_array($i[2], array(IMAGETYPE_JPEG, IMAGETYPE_PNG, IMAGETYPE_WEBP, IMAGETYPE_GIF))) return null;
    if ($i[2] === IMAGETYPE_GIF || $i[2] === IMAGETYPE_PNG) return $blob;
    $src = @imagecreatefromstring($blob);
    if (!$src) return null;
    $w = imagesx($src); $h = imagesy($src);
    $dst = imagecreatetruecolor($w, $h);
    imagefill($dst, 0, 0, imagecolorallocate($dst, 255, 255, 255));
    imagecopy($dst, $src, 0, 0, 0, 0, $w, $h);
    ob_start(); imagejpeg($dst, null, 92); $out = ob_get_clean();
    return $out !== '' ? $out : null;
}

function fetch_image($url, $root, &$files, &$warn, $no_images) {
    $name = preg_replace('/[^A-Za-z0-9._-]/', '_', basename(parse_url($url, PHP_URL_PATH)));
    if (!preg_match('/\.(jpe?g|png|gif)$/i', $name)) $name = preg_replace('/\.[a-z0-9]+$/i', '', $name) . '.jpg';
    if ($no_images) return IMG_DIR . $name;
    // local file (photos found outside the supplier site, content json "pictures")
    $blob = preg_match('~^https?://~i', $url) ? http_get($url) : (is_file($url) ? file_get_contents($url) : null);
    if ($blob === null) { $warn[] = "download failed: $url"; return null; }
    $blob = clean_image($blob);
    if ($blob === null) { $warn[] = "unsupported image: $url"; return null; }
    $hash = md5($blob);
    $rel = IMG_DIR . $name;
    $abs = "$root/image/$rel";
    if (is_file($abs) && md5_file($abs) !== $hash) {
        $rel = IMG_DIR . preg_replace('/(\.[a-z]+)$/i', '-' . substr($hash, 0, 8) . '$1', $name);
        $abs = "$root/image/$rel";
    }
    if (!is_file($abs)) {
        if (!is_dir(dirname($abs)) && !mkdir(dirname($abs), 0755, true)) fail('mkdir ' . dirname($abs));
        if (file_put_contents("$abs.tmp", $blob) !== strlen($blob) || !rename("$abs.tmp", $abs)) fail("write $abs");
    }
    $files[$rel] = $hash;
    return $rel;
}

function category_info($m) {
    $n = array();
    foreach (rows($m, "SELECT d.category_id, d.language_id, d.name, c.status FROM oc_category_description d JOIN oc_category c ON c.category_id=d.category_id") as $r)
        $n[$r['category_id']][$r['language_id']] = array('name' => oc_plain($r['name']), 'status' => (int)$r['status']);
    return $n;
}

function mc_linked_codes($m) {
    $c = array();
    foreach (rows($m, "SELECT upc FROM oc_product WHERE upc LIKE '%MC%'") as $r)
        foreach (preg_split('/[,;\s]+/', trim($r['upc'])) as $t)
            if (preg_match('/^1?MC-?(\d+)$/', $t, $mm)) $c[$mm[1]] = true;
    return $c;
}

function numeric_sku_max($m) {
    return (int)rows($m, "SELECT MAX(CAST(sku AS UNSIGNED)) mx FROM oc_product WHERE sku REGEXP '^[0-9]+$' AND CAST(sku AS UNSIGNED) < 100000")[0]['mx'];
}

// ---------------------------------------------------------------- build

function cmd_build($o) {
    $base = rtrim(need($o, 'base'), '/');
    $out = rtrim(need($o, 'out'), '/');
    $root = rtrim(need($o, 'root'), '/');
    $cdir = rtrim(need($o, 'content'), '/');
    $id = (int)need($o, 'id-start');
    $no_images = isset($o['no-images']);
    // codes relinked on dev before prod (prod still shows the old link until the same relink runs there)
    $allow_linked = isset($o['allow-linked']) ? explode(',', $o['allow-linked']) : array();
    if (!is_dir($out) && !mkdir($out, 0775, true)) fail("mkdir $out");

    $meta = json_decode(file_get_contents("$base/current/meta.json"), true);
    $rate = (float)$meta['usd_rate'];
    if ($rate < 30 || $rate > 80) fail("bad usd rate $rate");
    $plist = array(); foreach (load_tsv("$base/current/prices.tsv") as $r) $plist[$r['code']] = $r;
    $xml = array(); foreach (load_tsv("$base/current/xml.tsv") as $r) $xml[$r['code']] = $r;

    $prod = db_connect(need($o, 'prod-config'), true);
    $dev = db_connect(need($o, 'dev-config'), true);
    $dbs = array($prod, $dev);
    $taken = array(); $linked = array(); $cats = array(); $manuf = array(); $busy_ids = array();
    foreach ($dbs as $m) {
        foreach (rows($m, "SELECT keyword FROM oc_seo_url") as $r) $taken[mb_strtolower($r['keyword'])] = true;
        $linked += mc_linked_codes($m);
        $cats[$m->db_name] = category_info($m);
        foreach (rows($m, "SELECT manufacturer_id, name FROM oc_manufacturer") as $r) $manuf[$m->db_name][mb_strtolower(trim($r['name']))] = (int)$r['manufacturer_id'];
    }
    $sku_next = max(numeric_sku_max($prod), numeric_sku_max($dev)) + 1;
    $idx = attr_index($prod);

    $products = array(); $files = array(); $warn = array(); $errors = array();
    $preview = array(array('product_id', 'code', 'sku', 'status', 'qty', 'p2000', 'price_uah', 'category', 'brand', 'manufacturer_id', 'images', 'attrs(new)', 'name_ru'));
    foreach (load_tsv(need($o, 'list')) as $row) {
        $code = $row['code'];
        $err = function ($msg) use (&$errors, $code) { $errors[] = "$code: $msg"; };
        if (isset($linked[$code]) && !in_array($code, $allow_linked, true)) { $err('already linked on a site'); continue; }
        $c = json_decode((string)@file_get_contents("$cdir/$code.json"), true);
        if (!$c) { $err('content json missing or invalid'); continue; }
        if (!isset($plist[$code]) || $plist[$code]['p2000'] === '' || (float)$plist[$code]['p2000'] <= 0) { $err('no Ts2000 price'); continue; }
        if (!isset($xml[$code])) { $err('not in mc500.xml'); continue; }
        foreach (array('name_ru', 'name_uk', 'description_ru', 'description_uk') as $f) {
            $c[$f] = trim((string)(isset($c[$f]) ? $c[$f] : ''));
            if ($c[$f] === '') $err("$f empty");
            foreach (text_problems($c[$f]) as $b) $err("$f: $b");
        }
        if (preg_match('/\p{Cyrillic}/u', $c['name_uk']) && preg_match('/[\x{044b}\x{044d}\x{044a}\x{0451}]/u', $c['name_uk'])) $err('name_uk has Russian letters');
        if (preg_match('/[\x{0456}\x{0457}\x{0454}\x{0491}]/u', $c['name_ru'] . strip_tags($c['description_ru']))) $err('ru text has Ukrainian letters');
        if (preg_match('/[\x{044b}\x{044d}\x{044a}\x{0451}]/u', strip_tags($c['description_uk']))) $err('description_uk has Russian letters');
        $cid = (int)$row['category_id'];
        foreach ($dbs as $m) if (empty($cats[$m->db_name][$cid][LANG_RU]) || $cats[$m->db_name][$cid][LANG_RU]['status'] !== 1) $err("category $cid missing/disabled on {$m->db_name}");
        $brand = trim((string)$c['brand']);
        $mid = 0;
        if ($brand !== '') {
            $a = isset($manuf[$prod->db_name][mb_strtolower($brand)]) ? $manuf[$prod->db_name][mb_strtolower($brand)] : 0;
            $b = isset($manuf[$dev->db_name][mb_strtolower($brand)]) ? $manuf[$dev->db_name][mb_strtolower($brand)] : 0;
            if (!$a || $a !== $b) $err("manufacturer '$brand' missing or different ids (prod $a, dev $b)");
            $mid = $a;
        } else $warn[] = "$code: no brand";
        // attributes
        $attrs = array(); $new_attrs = 0;
        foreach (isset($c['attributes']) ? $c['attributes'] : array() as $at) {
            $a = array('name_ru' => attr_clean_name($at['name_ru']), 'name_uk' => attr_clean_name($at['name_uk']),
                       'text_ru' => trim($at['value_ru']), 'text_uk' => trim($at['value_uk']));
            if ($why = attr_row_defect($a)) { $err("attribute '{$a['name_ru']}': $why"); continue; }
            foreach (array($a['text_ru'], $a['text_uk'], $a['name_ru'], $a['name_uk']) as $t) foreach (text_problems($t) as $bb) $err("attribute '{$a['name_ru']}': $bb");
            if (!exact_pair_attr($prod, $a['name_ru'], $a['name_uk']) && !attr_find($idx, $a['name_ru'], $a['name_uk'], true, $how)) { $new_attrs++; $warn[] = "$code: new attribute '{$a['name_ru']}' / '{$a['name_uk']}'"; }
            $attrs[] = $a;
        }
        // pictures
        $gallery = array();
        $pics = array_filter(explode('|', $xml[$code]['pictures']));
        // supplier has no photos: use the ones listed in the content json (local paths relative to --content)
        if (!$pics && !empty($c['pictures'])) foreach ($c['pictures'] as $pp) $pics[] = $pp[0] === '/' ? $pp : "$cdir/$pp";
        foreach ($pics as $url) {
            $rel = fetch_image($url, $root, $files, $warn, $no_images);
            if ($rel !== null && !in_array($rel, $gallery, true)) $gallery[] = $rel;
        }
        $image = $gallery ? array_shift($gallery) : '';
        // keywords
        $kw = array();
        foreach (array('ru' => 'sug_translit_rus', 'uk' => 'sug_translit_ukr') as $l => $fn) {
            $k = cut(slug($c["name_$l"], $fn), 240); $base_k = $k; $i = 2;
            while (isset($taken[$k])) $k = $base_k . '-' . $i++;
            $taken[$k] = true; $kw[$l] = $k;
        }
        $p2000 = (float)$plist[$code]['p2000'];
        $price = mc_price_usd($p2000, $rate);
        $status = ($image !== '' && plain_len($c['description_ru']) > 0 && plain_len($c['description_uk']) > 0) ? 1 : 0;
        $p = array(
            'product_id' => $id++, 'code' => $code, 'upc' => UPC_PREFIX . $code, 'sku' => (string)$sku_next++,
            'quantity' => max(0, (int)$xml[$code]['stock']), 'price' => $price, 'manufacturer_id' => $mid, 'status' => $status,
            'image' => $image, 'gallery' => $gallery, 'category_id' => $cid,
            'category_ru' => $cats[$prod->db_name][$cid][LANG_RU]['name'], 'category_uk' => $cats[$prod->db_name][$cid][LANG_UK]['name'],
            'name_ru' => $c['name_ru'], 'name_uk' => $c['name_uk'],
            'description_ru' => htmlspecialchars($c['description_ru'], ENT_COMPAT, 'UTF-8'),
            'description_uk' => htmlspecialchars($c['description_uk'], ENT_COMPAT, 'UTF-8'),
            'keyword_ru' => $kw['ru'], 'keyword_uk' => $kw['uk'], 'attributes' => $attrs,
        );
        $products[] = $p;
        $preview[] = array($p['product_id'], $code, $p['sku'], $status, $p['quantity'], $p2000, round($price * SITE_RATE, 2), $p['category_ru'], $brand, $mid,
            ($image !== '' ? 1 : 0) + count($gallery), count($attrs) . "($new_attrs)", $c['name_ru']);
    }
    file_put_contents("$out/payload.json", json_encode(array('built' => date('c'), 'usd_rate' => $rate, 'no_images' => $no_images, 'products' => $products),
        JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE));
    file_put_contents("$out/files.json", json_encode($files, JSON_PRETTY_PRINT));
    $fh = fopen("$out/preview.tsv", 'w'); foreach ($preview as $r) fwrite($fh, implode("\t", $r) . "\n"); fclose($fh);
    file_put_contents("$out/warnings.txt", implode("\n", array_merge($errors ? array('ERRORS:') : array(), $errors, array('WARNINGS:'), $warn)) . "\n");
    say('products ' . count($products) . ', files ' . count($files) . ', errors ' . count($errors) . ', warnings ' . count($warn) . ", out $out");
    if ($errors) { foreach ($errors as $e) say("  ERROR $e"); exit(1); }
}

/** Attribute id whose ru and uk names equal the pair exactly, in any group (tip attributes live in group 11); 0 if none or ambiguous. */
function exact_pair_attr($m, $ru, $uk) {
    static $map = array();
    $db = $m->db_name;
    if (!isset($map[$db])) {
        $map[$db] = array();
        foreach (rows($m, "SELECT r.attribute_id id, r.name ru, u.name uk FROM oc_attribute_description r
                           JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=" . LANG_UK . "
                           WHERE r.language_id=" . LANG_RU) as $x)
            $map[$db][mb_strtolower(oc_plain($x['ru'])) . '|' . mb_strtolower(oc_plain($x['uk']))][] = (int)$x['id'];
    }
    $k = mb_strtolower(oc_plain($ru)) . '|' . mb_strtolower(oc_plain($uk));
    return isset($map[$db][$k]) && count($map[$db][$k]) === 1 ? $map[$db][$k][0] : 0;
}

// ---------------------------------------------------------------- apply / rollback

function resolve_attribute($m, $a, &$created, $dry) {
    static $idx = array(), $new = array();
    $db = $m->db_name;
    if (!isset($idx[$db])) $idx[$db] = attr_index($m);
    $k = $db . '|' . attr_key($a['name_ru']) . '|' . attr_key($a['name_uk']);
    if (isset($new[$k])) return $new[$k];
    if ($aid = exact_pair_attr($m, $a['name_ru'], $a['name_uk'])) return $aid;
    $aid = attr_find($idx[$db], $a['name_ru'], $a['name_uk'], true, $how);
    if ($aid) return $aid;
    if ($dry) { $created[] = array('attribute_id' => 0, 'name_uk' => $a['name_uk'], 'name_ru' => $a['name_ru']); return $new[$k] = -count($created); }
    $aid = attr_create($m, $a['name_ru'], $a['name_uk']);
    $created[] = array('attribute_id' => $aid, 'name_uk' => $a['name_uk'], 'name_ru' => $a['name_ru']);
    return $new[$k] = $aid;
}

function cmd_apply($o) {
    $payload_file = need($o, 'payload');
    $journal_file = need($o, 'journal');
    $dry = isset($o['dry-run']);
    if (!$dry && file_exists($journal_file)) fail("journal $journal_file already exists");
    $P = json_decode(file_get_contents($payload_file), true);
    if (!$P || empty($P['products'])) fail('empty payload');
    if (!empty($P['no_images'])) fail('payload was built with --no-images');
    $m = db_connect(need($o, 'config'), false);
    say('DB=' . $m->db_name . ($dry ? ' (dry run, rolled back at the end)' : ''));
    $ids = array_column($P['products'], 'product_id');
    $created = array();
    q($m, 'START TRANSACTION');
    try {
        $busy = rows($m, 'SELECT product_id FROM oc_product WHERE product_id IN (' . implode(',', array_map('intval', $ids)) . ')');
        if ($busy) throw new RuntimeException('product_id already used: ' . implode(',', array_column($busy, 'product_id')));
        $linked = mc_linked_codes($m);
        foreach ($P['products'] as $p) {
            if (isset($linked[$p['code']])) throw new RuntimeException("{$p['code']} is already linked on this site");
            if (rows($m, 'SELECT 1 FROM oc_product WHERE upc=' . e($m, $p['upc']))) throw new RuntimeException("upc {$p['upc']} already exists on this site");
            if (rows($m, 'SELECT 1 FROM oc_product WHERE sku=' . e($m, $p['sku']))) throw new RuntimeException("sku {$p['sku']} taken");
            foreach (array_unique(array($p['keyword_uk'], $p['keyword_ru'])) as $k)
                if (rows($m, 'SELECT seo_url_id FROM oc_seo_url WHERE keyword=' . e($m, $k))) throw new RuntimeException("seo keyword taken: $k");
            if (!rows($m, 'SELECT 1 FROM oc_category WHERE status=1 AND category_id=' . (int)$p['category_id'])) throw new RuntimeException("category {$p['category_id']} missing/disabled");
            if ($p['manufacturer_id'] && !rows($m, 'SELECT 1 FROM oc_manufacturer WHERE manufacturer_id=' . (int)$p['manufacturer_id'])) throw new RuntimeException("manufacturer {$p['manufacturer_id']} missing");
        }
        foreach ($P['products'] as $p) {
            $pid = (int)$p['product_id'];
            q($m, "INSERT INTO oc_product SET product_id=$pid, model='', sku=" . e($m, $p['sku']) . ", upc=" . e($m, $p['upc']) . ", ean='', jan='', isbn='', mpn='', location='',
                quantity=" . (int)$p['quantity'] . ", stock_status_id=" . STOCK_STATUS_ID . ", image=" . e($m, $p['image']) . ", manufacturer_id=" . (int)$p['manufacturer_id'] . ",
                shipping=1, price=" . sprintf('%.4F', $p['price']) . ", cost_price=0, points=0, tax_class_id=0, date_available=CURDATE(),
                weight=0, weight_class_id=1, length=0, width=0, height=0, length_class_id=1, subtract=0, minimum=1, sort_order=0, status=" . (int)$p['status'] . ",
                date_added=NOW(), date_modified=NOW(), unixml_feed='', unixml_link='', viewed=0, oct_stickers=''");
            foreach (array(LANG_UK => 'uk', LANG_RU => 'ru') as $lang => $l) {
                $name = $p["name_$l"];
                q($m, "INSERT INTO oc_product_description SET product_id=$pid, language_id=$lang, name=" . e($m, oc_fit($name, 255)) . ", featured='', fimage='', video1='',
                    html_slick_listing='', html_product_right='', html_product_tab='', tab_title='', description=" . e($m, $p["description_$l"]) . ",
                    tag='', meta_title=" . e($m, oc_fit(meta_title($name, $lang), 255)) . ", meta_description=" . e($m, oc_fit(meta_description($name, $p["category_$l"], $lang), 255)) . ",
                    meta_keyword='', custom_alt='', custom_h1='', custom_h2='', custom_imgtitle='', custom_title='', default_meta=0");
                q($m, "INSERT INTO oc_seo_url SET store_id=0, language_id=$lang, query='product_id=$pid', keyword=" . e($m, $p["keyword_$l"]));
            }
            q($m, "INSERT INTO oc_product_to_category SET product_id=$pid, category_id=" . (int)$p['category_id']);
            q($m, "INSERT INTO oc_product_to_store SET product_id=$pid, store_id=0");
            q($m, "INSERT INTO oc_product_to_layout SET product_id=$pid, store_id=0, layout_id=0");
            foreach ($p['gallery'] as $i => $img) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, $img) . ", sort_order=$i");
            $seen = array();
            foreach ($p['attributes'] as $a) {
                if ($why = attr_row_defect($a)) throw new RuntimeException("$pid attribute '{$a['name_ru']}': $why");
                $aid = resolve_attribute($m, $a, $created, $dry);
                if (isset($seen[$aid])) continue;
                $seen[$aid] = true;
                if ($aid <= 0) continue; // dry run: attribute not created
                attr_write_row($m, $pid, $aid, $a['text_ru'], $a['text_uk']);
            }
        }
        $in = implode(',', array_map('intval', $ids));
        $chk = rows($m, "SELECT (SELECT COUNT(*) FROM oc_product WHERE product_id IN ($in)) p,
            (SELECT COUNT(*) FROM oc_product_description WHERE product_id IN ($in)) d,
            (SELECT COUNT(*) FROM oc_seo_url WHERE query IN ('product_id=" . implode("','product_id=", array_map('intval', $ids)) . "')) s,
            (SELECT COUNT(*) FROM oc_product_to_category WHERE product_id IN ($in)) c,
            (SELECT COUNT(*) FROM oc_product_to_store WHERE product_id IN ($in)) st,
            (SELECT COUNT(*) FROM oc_product_to_layout WHERE product_id IN ($in)) l,
            (SELECT COUNT(*) FROM oc_product_image WHERE product_id IN ($in)) i,
            (SELECT COUNT(*) FROM oc_product_attribute WHERE product_id IN ($in)) a")[0];
        $n = count($ids);
        say("inserted: products={$chk['p']} descriptions={$chk['d']} seo={$chk['s']} categories={$chk['c']} stores={$chk['st']} layouts={$chk['l']} gallery={$chk['i']} attribute rows={$chk['a']} new attributes=" . count($created));
        if ($chk['p'] != $n || $chk['d'] != 2 * $n || $chk['s'] != 2 * $n || $chk['c'] != $n || $chk['st'] != $n || $chk['l'] != $n)
            throw new RuntimeException('verification counts do not match');
        if ($created) say('new attributes: ' . implode(' | ', array_map(function ($a) { return $a['name_ru'] . ' / ' . $a['name_uk']; }, $created)));
        verify_import_text($m, $ids, array_column($created, 'attribute_id'));
        verify_import_attrs($m, $ids);
        if ($dry) { q($m, 'ROLLBACK'); say('dry run: rolled back'); return; }
        $journal = array('db' => $m->db_name, 'applied' => date('c'), 'product_ids' => $ids, 'created_attributes' => $created, 'payload' => $payload_file);
        if (file_put_contents($journal_file, json_encode($journal, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE)) === false) throw new RuntimeException('cannot write journal');
        q($m, 'COMMIT');
        say("committed; journal $journal_file");
    } catch (Exception $ex) {
        q($m, 'ROLLBACK');
        fail('rolled back: ' . $ex->getMessage());
    }
}

function cmd_rollback($o) {
    $J = json_decode(file_get_contents(need($o, 'journal')), true);
    if (!$J || empty($J['product_ids'])) fail('bad journal');
    $m = db_connect(need($o, 'config'), false);
    if ($m->db_name !== $J['db']) fail("journal is for {$J['db']}, config points to {$m->db_name}");
    $dry = isset($o['dry-run']);
    $in = implode(',', array_map('intval', $J['product_ids']));
    $seo = "'product_id=" . implode("','product_id=", array_map('intval', $J['product_ids'])) . "'";
    q($m, 'START TRANSACTION');
    try {
        foreach (array('oc_product_attribute', 'oc_product_special', 'oc_product_discount', 'oc_product_image', 'oc_product_to_layout', 'oc_product_to_store',
                       'oc_product_to_category', 'oc_product_description', 'oc_product') as $t) {
            q($m, "DELETE FROM $t WHERE product_id IN ($in)"); echo "$t=", $m->affected_rows, ' ';
        }
        q($m, "DELETE FROM oc_seo_url WHERE query IN ($seo)"); echo 'oc_seo_url=', $m->affected_rows, ' ';
        $kept = 0; $removed = 0;
        foreach ($J['created_attributes'] as $a) {
            $aid = (int)$a['attribute_id'];
            if (!$aid) continue;
            if (rows($m, "SELECT 1 FROM oc_product_attribute WHERE attribute_id=$aid LIMIT 1")) { $kept++; continue; }
            q($m, "DELETE FROM oc_attribute_description WHERE attribute_id=$aid");
            q($m, "DELETE FROM oc_attribute WHERE attribute_id=$aid");
            $removed++;
        }
        say("attributes removed=$removed kept(in use)=$kept");
        if ($dry) { q($m, 'ROLLBACK'); say('dry run: rolled back'); return; }
        q($m, 'COMMIT');
        say('committed');
    } catch (Exception $ex) {
        q($m, 'ROLLBACK');
        fail('rolled back: ' . $ex->getMessage());
    }
}

// ---------------------------------------------------------------- image copies to another site root

function cmd_sync_files($o) {
    $files = json_decode(file_get_contents(need($o, 'manifest')), true);
    $from = rtrim(need($o, 'from'), '/');
    $to = rtrim(need($o, 'to'), '/');
    $log = need($o, 'created-log');
    $dry = isset($o['dry-run']);
    if (!$dry && file_exists($log)) fail("created-log $log already exists");
    $copy = array(); $same = 0; $conflict = array();
    foreach ($files as $rel => $hash) {
        $src = "$from/image/$rel"; $dst = "$to/image/$rel";
        if (!is_file($src) || md5_file($src) !== $hash) fail("source missing or changed: $src");
        if (is_file($dst)) { if (md5_file($dst) === $hash) $same++; else $conflict[] = $rel; }
        else $copy[] = $rel;
    }
    if ($conflict) fail("different files already exist at the target, nothing copied:\n  " . implode("\n  ", $conflict));
    say('to copy=' . count($copy) . ' identical already=' . $same . ($dry ? ' (dry run)' : ''));
    if ($dry) return;
    $fh = fopen($log, 'w');
    foreach ($copy as $rel) {
        $dst = "$to/image/$rel";
        if (!is_dir(dirname($dst)) && !mkdir(dirname($dst), 0755, true)) fail('mkdir ' . dirname($dst));
        if (!copy("$from/image/$rel", $dst)) fail("copy $rel");
        fwrite($fh, $rel . "\t" . $files[$rel] . "\n");
    }
    fclose($fh);
    say('copied ' . count($copy) . "; log $log");
}

function cmd_remove_files($o) {
    $log = need($o, 'created-log');
    $root = rtrim(need($o, 'root'), '/');
    $dry = isset($o['dry-run']);
    $del = 0; $changed = 0; $gone = 0;
    foreach (file($log, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $line) {
        list($rel, $hash) = explode("\t", $line);
        $abs = "$root/image/$rel";
        if (!is_file($abs)) { $gone++; continue; }
        if (md5_file($abs) !== $hash) { $changed++; say("kept (content changed since copy): $rel"); continue; }
        if (!$dry && !unlink($abs)) fail("unlink $abs");
        $del++;
    }
    say("removed=$del kept(changed)=$changed missing=$gone" . ($dry ? ' (dry run)' : ''));
}

$o = opts();
switch ($o['_cmd']) {
    case 'build': cmd_build($o); break;
    case 'apply': cmd_apply($o); break;
    case 'rollback': cmd_rollback($o); break;
    case 'sync-files': cmd_sync_files($o); break;
    case 'remove-files': cmd_remove_files($o); break;
    default: fail('usage: build|apply|rollback|sync-files|remove-files ...');
}
