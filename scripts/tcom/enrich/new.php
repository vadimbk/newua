<?php
/**
 * new.php: in-stock Technocom goods without a card -> new cards that go through the same enrichment as the old ones
 * (Vadym 2026-12-22 "Единый импорт Tcom": in-stock codes without a card are created enriched; manual run, cron only on his word).
 *
 * Input: new_codes.tsv of tcom_codes.php plan (in-stock supplier codes that no card carries).
 * Read only on both DBs; writes files into the work dir <W> for facts.py / build.py / jobs.py / content.py / tcom_enrich.php:
 *   dump_ls_0.json  {}  (no old cards in this run)
 *   dump_new.json   pid -> card stub in the dump format, flagged "new" (facts.py reads it)
 *   brands_ls.json  manufacturer id -> name
 *   create.json     pid -> "create" block of tcom_enrich.php (content.py puts it into content.json)
 *   new_report.tsv  codes not created and why
 * Rules:
 *   skip list scripts/tcom/new_skip.tsv (code or code prefix, reason): Vadym's decisions (LED Star bulbs 28-, 2026-12-20);
 *   name RU/UK, brand: the supplier page (save/tcom/content/pages.jsonl, tcom_pages_fetch.py + tcom_pages_parse.py first);
 *   price: price list USD (save/tcom/research_20261220/tcom.tsv or --prices) x1.5, x1.4 above 30 USD, never below 45 there
 *          (Vadym 2026-12-20, same as tcom_import_build.php); no price -> not created;
 *   category: the category most of our EMT cards of the same supplier category sit in (both DBs must have it enabled);
 *   manufacturer: the supplier brand when it exists once on both DBs with the same id, else not created;
 *   product_id / sku: next free on both DBs (the same card then goes to prod with the same ids);
 *   SEO keywords: translit of the name, free on both DBs; meta title/description stay empty (SeoFormulas builds them);
 *   the same goods already sold from another supplier (a model token of the name on an enabled card of the same brand,
 *   or the same name) -> not created, reported.
 * Usage: lsphp74 new.php build --codes=<new_codes.tsv> --work=<W> [--prices=<tcom.tsv>]
 */
require_once __DIR__ . '/../../lib/import_common.php';
require_once __DIR__ . '/../../lib/attr_common.php';
error_reporting(E_ALL);
mb_internal_encoding('UTF-8');
$ROOT = dirname(__DIR__, 3);
require $ROOT . '/html/system/library/seo_url_generator/translit/ukr.php';
require $ROOT . '/html/system/library/seo_url_generator/translit/rus.php';

function slug($name, $fn) { return trim(preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($fn(oc_plain($name)))), '-'); }
function price_usd($usd) { return ceil(($usd > 30 ? max($usd * 1.4, 45) : $usd * 1.5) * 100 - 1e-6) / 100; }
function nkey($s) { return preg_replace('/[^\p{L}\p{N}]+/u', '', mb_strtolower(str_replace(array('ё', 'Ё'), 'е', oc_plain($s)))); }
/** model-like tokens: letters and digits mixed, 3+ chars (ZD-725D, 939D-II, PS-06A) */
function model_tokens($s) {
    $out = array();
    foreach (preg_split('/[\s,;()]+/u', oc_plain($s)) as $t) {
        $t = trim($t, '.-/');
        $t = preg_replace('/\x{00B0}[CF]$/u', '', $t);                                   // 160-480\u00b0C is a range, not a model
        if (mb_strlen($t) >= 3 && preg_match('/\d/', $t) && preg_match('/[A-Za-z]/', $t) && !preg_match('/^[\d.,]+(V|W|A|mm|mAh|Hz|K|Ah|Wh)$/i', $t)) {
            $out[] = str_replace('-', '', mb_strtoupper($t));                    // UT-33D+ and UT33D+ are one model
            // the series without a suffix: other suppliers write Sn60Pb40 for Tcom's Sn60Pb40-SW26
            if (preg_match('/^(.*\d.*)-[A-Za-z0-9]+$/', $t, $x) && preg_match('/[A-Za-z]/', $x[1]) && mb_strlen($x[1]) >= 4) $out[] = str_replace('-', '', mb_strtoupper($x[1]));
        }
    }
    // a quoted product name is a model too: Kontakt Chemie "KONTAKT 60", "DUST OFF 67"
    if (preg_match_all('/"([^"]{3,40})"/u', oc_plain($s), $q)) foreach ($q[1] as $t) $out[] = 'Q:' . mb_strtoupper(preg_replace('/\s+/u', ' ', trim($t)));
    return array_values(array_unique($out));
}
/** the first three words of a name, lower case, without digits: the kind of goods ("паяльный флюс гель") */
function type_words($s) {
    $w = preg_split('/[^\p{L}]+/u', mb_strtolower(oc_plain($s)), -1, PREG_SPLIT_NO_EMPTY);
    return array_slice(array_values(array_filter($w, function ($x) { return mb_strlen($x) > 2; })), 0, 3);
}
/** numbers with units of a name, normalised: "1,5мм 100г" -> "1.5mm|100g"; equal signatures = the same size/pack */
function unit_sig($s) {
    $map = array('мм' => 'mm', 'mm' => 'mm', 'г' => 'g', 'гр' => 'g', 'g' => 'g', 'грамм' => 'g', 'кг' => 'kg', 'мл' => 'ml', 'ml' => 'ml', 'л' => 'l',
                 'вт' => 'w', 'w' => 'w', 'в' => 'v', 'v' => 'v', 'м' => 'm', 'метр' => 'm', 'метра' => 'm', 'метров' => 'm', 'а' => 'a', 'a' => 'a', 'ач' => 'ah', 'ah' => 'ah');
    preg_match_all('/(?<![\p{L}\d.,])(?<![\p{L}\d]-)(\d+(?:[.,]\d+)?)\s*(грамм|метров|метра|метр|мм|mm|гр|г|g|кг|мл|ml|л|вт|w|ач|ah|в|v|м|а|a)(?![\p{L}])/ui', oc_plain($s), $mm, PREG_SET_ORDER);
    $o = array();
    foreach ($mm as $x) { $n = str_replace(',', '.', $x[1]); if (strpos($n, '.') !== false) $n = rtrim(rtrim($n, '0'), '.'); $o[] = $n . $map[mb_strtolower($x[2])]; }
    // colour words: a black and a blue tube of one size are different goods
    foreach (array('черн' => 'black', 'чёрн' => 'black', 'бел' => 'white', 'красн' => 'red', 'син' => 'blue', 'голуб' => 'blue', 'зел' => 'green', 'желт' => 'yellow',
                   'жёлт' => 'yellow', 'прозрачн' => 'clear', 'сер' => 'grey', 'корич' => 'brown', 'оранж' => 'orange', 'фиолет' => 'violet') as $w => $c)
        if (preg_match('/(?<![\p{L}])' . $w . '(ый|ий|ой|ая|яя|ое|ее|ые|ие|ого|его|ых|их)(?![\p{L}])/ui', oc_plain($s))) $o[] = $c;   // "бел" alone would hit "Бельгия"
    // conductor material: CCA and CU cables of one size are different goods (7-0612A / 7-0612)
    if (preg_match('/(?<![A-Za-z])CCA(?![A-Za-z])/', oc_plain($s))) $o[] = 'cca';
    elseif (preg_match('/(?<![A-Za-z])CU(?![A-Za-z])|медн/ui', oc_plain($s))) $o[] = 'cu';
    sort($o); return implode('|', array_unique($o));
}

$o = opts();
$W = rtrim(need($o, 'work'), '/'); if (!is_dir($W)) mkdir($W, 0775, true);
$base = "$ROOT/save/tcom";
$dev = db_connect("$ROOT/html/config.php", true);
$prod = db_connect('/var/www/radio-shop.com.ua/html/config.php', true);

// supplier data
$codes = array(); foreach (array_slice(file(need($o, 'codes'), FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if ($c[0] !== '') $codes[] = $c[0]; }
$force = array();   // codes checked by hand as other goods than the card with the same model token (code, reason)
if (is_file("$ROOT/scripts/tcom/new_force.tsv")) foreach (file("$ROOT/scripts/tcom/new_force.tsv", FILE_IGNORE_NEW_LINES) as $l) { if ($l === '' || $l[0] === '#') continue; $c = explode("\t", $l); $force[mb_strtoupper($c[0])] = $c[1] ?? ''; }
$same = array();    // codes whose goods a card already sells, decided by hand (code, product_id)
foreach (file("$ROOT/scripts/tcom/new_same.tsv", FILE_IGNORE_NEW_LINES) as $l) { if ($l === '' || $l[0] === '#') continue; $c = explode("\t", $l); $same[mb_strtoupper($c[0])] = $c[1] ?? ''; }
$alias = array();   // supplier brand -> our manufacturer name
foreach (file("$ROOT/scripts/tcom/new_brands.tsv", FILE_IGNORE_NEW_LINES) as $l) { if ($l === '' || $l[0] === '#') continue; $c = explode("\t", $l); $alias[mb_strtolower(trim($c[0]))] = trim($c[1]); }
$skip = array(); foreach (file("$ROOT/scripts/tcom/new_skip.tsv", FILE_IGNORE_NEW_LINES) as $l) { if ($l === '' || $l[0] === '#') continue; $c = explode("\t", $l); $skip[$c[0]] = $c[1] ?? ''; }
$site = array(); foreach (file("$base/research_20261220/site.tsv", FILE_IGNORE_NEW_LINES) as $l) { $c = explode("\t", $l); $site[mb_strtoupper($c[0])] = $c; }
$prices = array(); $group = array();
foreach (file($o['prices'] ?? "$base/research_20261220/tcom.tsv", FILE_IGNORE_NEW_LINES) as $l) { $c = explode("\t", $l); if (isset($c[3])) { $prices[mb_strtoupper($c[0])] = (float)$c[3]; $group[mb_strtoupper($c[0])] = $c[1]; } }
// supplier category of a code: price list group (267 groups), else the site top section (28)
$scat = function ($cu) use ($group, $site) { if (!empty($group[$cu])) return 'g:' . $group[$cu]; return isset($site[$cu][11]) ? 's:' . $site[$cu][11] : ''; };
$stock = array(); $f = fopen("$base/stock/stock.tsv", 'r'); fgetcsv($f, 0, "\t"); while (($r = fgetcsv($f, 0, "\t")) !== false) $stock[mb_strtoupper($r[0])] = (int)($r[3] ?? 0); fclose($f);
$pages = array(); foreach (new SplFileObject("$base/content/pages.jsonl") as $l) { if (trim($l) === '') continue; $p = json_decode($l, true); $pages[mb_strtoupper($p['code'])] = $p; }

// both DBs
$taken = array(); $cats = array(); $manuf = array(); $sku = 0; $id = 0; $emt = array();
foreach (array($prod, $dev) as $m) {
    foreach (rows($m, 'SELECT keyword FROM oc_seo_url') as $r) $taken[mb_strtolower($r['keyword'])] = true;
    foreach (rows($m, 'SELECT d.category_id, d.language_id, d.name, c.status FROM oc_category_description d JOIN oc_category c USING(category_id)') as $r)
        $cats[$m->db_name][$r['category_id']][$r['language_id']] = array(oc_plain($r['name']), (int)$r['status']);
    foreach (rows($m, 'SELECT manufacturer_id, name FROM oc_manufacturer') as $r) $manuf[$m->db_name][mb_strtolower(trim(oc_plain($r['name'])))][] = (int)$r['manufacturer_id'];
    $sku = max($sku, (int)rows($m, "SELECT MAX(CAST(sku AS UNSIGNED)) s FROM oc_product WHERE sku REGEXP '^[0-9]+$' AND CAST(sku AS UNSIGNED) < 100000")[0]['s']);
    $id = max($id, (int)rows($m, 'SELECT MAX(product_id) i FROM oc_product')[0]['i']);
}
// category vote: supplier category of the code -> our categories of the EMT cards of that supplier category (ls)
$vote = array(); $members = array();
foreach (rows($dev, "SELECT p.upc, pc.category_id, d.name FROM oc_product p JOIN oc_product_to_category pc USING(product_id) JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=2 WHERE p.status=1 AND p.upc LIKE 'EMT-%' AND p.upc NOT LIKE '%,%'") as $r) {
    $code = mb_strtoupper(substr(trim($r['upc']), 4));
    foreach (array_unique(array_filter(array($scat($code), isset($site[$code][11]) ? 's:' . $site[$code][11] : ''))) as $sc) {
        $vote[$sc][$r['category_id']] = ($vote[$sc][$r['category_id']] ?? 0) + 1;
        $members[$sc][] = array(type_words($r['name']), (int)$r['category_id']);
    }
}
// enabled cards for the "same goods" check
$live = array(); $liveName = array(); $liveAny = array(); $liveList = array();
foreach (rows($dev, "SELECT p.product_id, p.manufacturer_id, p.upc, d.name FROM oc_product p JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=2 WHERE p.status=1") as $r) {
    $liveName[nkey($r['name'])][] = $r['product_id'];
    $liveList[] = array($r['product_id'] . ' ' . $r['upc'], mb_strtoupper(preg_replace('/\s+/u', ' ', oc_plain($r['name']))), unit_sig($r['name']));
    foreach (model_tokens($r['name']) as $t) { $live[$r['manufacturer_id']][$t][] = $r['product_id'] . ' ' . $r['upc']; $liveAny[$t][] = array($r['product_id'] . ' ' . $r['upc'], unit_sig($r['name'])); }
}
$brands = array(); foreach (rows($dev, 'SELECT manufacturer_id, name FROM oc_manufacturer') as $r) $brands[$r['manufacturer_id']] = oc_plain($r['name']);

$dump = array(); $create = array(); $report = array(array('code', 'reason', 'supplier name'));
// upc codes are Latin only (2026-12-29): supplier data typed with a Cyrillic letter ("5-0115А") is found by the Latin code too
require_once __DIR__ . '/../../lib/upc_lat.php';
foreach (array('site', 'prices', 'pages', 'stock', 'group') as $v) foreach ($$v as $k => $x) { $l = look_lat((string)$k); if (!isset(${$v}[$l])) ${$v}[$l] = $x; }
foreach ($codes as $code) {
    $cu = mb_strtoupper($code); $sname = isset($site[$cu]) ? $site[$cu][2] : '';
    $no = function ($why) use (&$report, $code, $sname) { $report[] = array($code, $why, $sname); };
    foreach ($skip as $k => $why) if ($cu === mb_strtoupper($k) || (substr($k, -1) === '-' && strpos($cu, mb_strtoupper($k)) === 0)) { $no("skip list: $why"); continue 2; }
    $p = $pages[$cu] ?? null;
    if (!$p || trim($p['name_ru']) === '' || trim($p['name_uk']) === '') { $no('no supplier page with RU and UK names (run tcom_pages_fetch.py + tcom_pages_parse.py)'); continue; }
    $usd = $prices[$cu] ?? 0; if ($usd <= 0) { $no('no price list price'); continue; }
    if (!isset($site[$cu])) { $no('not in the site listing'); continue; }
    $cid = 0; $sc = $scat($cu);
    // the category of the card of the same supplier group whose name shares the most leading type words
    // ("Паяльный флюс-гель" -> a flux card), the group majority only when no name shares a word
    foreach (array($sc, isset($site[$cu][11]) ? 's:' . $site[$cu][11] : '') as $k) {
        if ($k === '' || empty($vote[$k])) continue;
        $tw = type_words($p['name_ru']); $best = 0; $bc = array();
        foreach ($members[$k] as $mbr) { $n = count(array_intersect($tw, $mbr[0])); if ($n > $best) { $best = $n; $bc = array(); } if ($n === $best && $n > 0) $bc[$mbr[1]] = ($bc[$mbr[1]] ?? 0) + 1; }
        if ($bc) { arsort($bc); $cid = (int)array_key_first($bc); } else { arsort($vote[$k]); $cid = (int)array_key_first($vote[$k]); }
        $sc = $k; break;
    }
    if (!$cid) { $no("no category: none of our EMT cards sits in supplier category $sc"); continue; }
    foreach (array($prod, $dev) as $m) if (empty($cats[$m->db_name][$cid][2][1])) { $no("category $cid missing or disabled on {$m->db_name}"); continue 2; }
    $b = trim($p['brand'] !== '' ? $p['brand'] : 'Tcom'); $b = mb_strtolower($alias[mb_strtolower($b)] ?? $b);
    $mid = $manuf[$dev->db_name][$b] ?? array();
    if (count($mid) !== 1 || count($manuf[$prod->db_name][$b] ?? array()) !== 1) { $no("manufacturer '$p[brand]' not once on both DBs (scripts/tcom/new_brands.tsv maps supplier brands)"); continue; }
    $mid = $mid[0];
    if (isset($same[$cu])) { $no("same goods as card {$same[$cu]} (scripts/tcom/new_same.tsv)"); continue; }
    if (isset($liveName[nkey($p['name_ru'])])) { $no('same name on card ' . implode(' ', $liveName[nkey($p['name_ru'])])); continue; }
    $hits = array(); foreach (model_tokens($p['name_ru']) as $t) foreach ($live[$mid][$t] ?? array() as $h) $hits[$h] = $t;
    // a token on 3+ cards of the brand is a family or a generic word (4PIN, RJ-45, CAT.5E, W-1-H), not a model
    foreach ($hits as $h => $t) if (count($live[$mid][$t]) > 2) unset($hits[$h]);
    // a family token or a quoted name (on cards of any brand: other suppliers name the brand differently) counts
    // when the numbers with units are the same too (Cynel Sn60Pb40-SW26 1,5 mm 100 g; "KONTAKT 60" 200 ml)
    $sig = unit_sig($p['name_ru']);
    if ($sig !== '') foreach (model_tokens($p['name_ru']) as $t) {
        foreach ($liveAny[$t] ?? array() as $x) if ($x[1] === $sig) $hits[$x[0]] = "$t $sig";
        if (strpos($t, 'Q:') === 0) foreach ($liveList as $x) if ($x[2] === $sig && mb_strpos($x[1], substr($t, 2)) !== false) $hits[$x[0]] = "$t $sig";   // other suppliers write it without quotes
    }
    if ($hits && isset($force[$cu])) $hits = array();
    if ($hits) { $x = array(); foreach ($hits as $h => $t) $x[] = "$t: $h"; $no('maybe the same goods: ' . implode('; ', array_slice($x, 0, 3))); continue; }
    $kw = array();
    foreach (array(2 => array('name_ru', 'sug_translit_rus'), 3 => array('name_uk', 'sug_translit_ukr')) as $l => $x) {
        $s0 = mb_substr(slug($p[$x[0]], $x[1]), 0, 240); $k = $s0; $i = 2;
        while (isset($taken[$k])) $k = $s0 . '-' . $i++;
        $taken[$k] = true; $kw[$l] = $k;
    }
    $pid = ++$id;
    $dump[$pid] = array('product_id' => (string)$pid, 'manufacturer_id' => (string)$mid, 'sku' => (string)($sku + 1), 'upc' => 'EMT-' . look_lat($code), 'status' => '1',
        'quantity' => (string)max(0, $stock[$cu] ?? 0), 'image' => '', 'name' => array('2' => $p['name_ru'], '3' => $p['name_uk']),
        'desc' => array('2' => '', '3' => ''), 'images' => array(), 'attrs' => array(), 'new' => 1);
    $create[$pid] = array('sku' => (string)++$sku, 'upc' => 'EMT-' . look_lat($code), 'quantity' => max(0, $stock[$cu] ?? 0), 'price' => price_usd($usd),
        'cost_price' => 0, 'usd' => $usd, 'name' => array('2' => $p['name_ru'], '3' => $p['name_uk']),
        'meta_title' => array('2' => '', '3' => ''), 'meta_description' => array('2' => '', '3' => ''),
        'keyword' => $kw, 'category_id' => $cid, 'category' => array('2' => $cats[$dev->db_name][$cid][2][0], '3' => $cats[$dev->db_name][$cid][3][0] ?? ''),
        'manufacturer' => $brands[$mid]);
}
$put = function ($f, $j) use ($W) { file_put_contents("$W/$f", json_encode($j, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); };
$put('dump_ls_0.json', new stdClass()); $put('dump_new.json', $dump); $put('brands_ls.json', $brands); $put('create.json', $create);
file_put_contents("$W/new_report.tsv", implode("\n", array_map(function ($r) { return implode("\t", $r); }, $report)) . "\n");
say(count($codes) . ' codes: ' . count($create) . ' cards prepared (product_id ' . ($create ? min(array_keys($create)) . '-' . max(array_keys($create)) : '-') . '), ' . (count($report) - 1) . " not created (new_report.tsv)");
