<?php
/**
 * new.php: new Grand Instrument products (upc GI-<article>) for the card pipeline of scripts/gi_enrich. Read only, no downloads. lsphp74.
 *
 *   candidates --work=<W> --feed=<toptul_feed.xml> --csv=<5_toptul.csv> --prod-config=<config.php> --dev-config=<config.php>
 *              [--categories=<json {feed category name: site category_id}>]
 *
 * Candidates = articles of the Prom feed toptul.online that are in today's parser CSV (in stock at the supplier: the prod cron
 * Toptul-parsing-23062026 keeps such cards updated) and are on no card of prod or ls:
 *   - not linked: GI-/1GI- upc on either DB, Cyrillic look-alike letters folded;
 *   - not an article of another product (name, upc, model, mpn tokens) on either DB;
 *   - not inside another GI code (GI-FSEB1240G for FSEB1240: a variant or a duplicate) - these go to the skipped list for a look.
 * Category: the approved map (--categories) first, else the vote of existing GI cards of the same feed category (one category
 * holds >= 70 %), else the item is not imported (Vadym 2026-12-23: no existing category -> no card; listed in new_category_todo.tsv
 * for information only). The brand is checked later on the supplier page (build.py): only
 * brands of grandinstrument.ua that already have GI cards on prod.
 *
 * Out, in <W>:
 *   new.json       product_id -> what the import writes besides the content: upc, sku, price (USD = CSV UAH / 45, as the cron),
 *                  quantity, cost_price, category, names (feed, quotes fixed), SEO keywords, meta. product_id and sku follow the maximum
 *                  of both DBs, so a card has one id and one sku on ls and on prod.
 *   dump_new.json  the same cards in the dump format of the existing ones (dump_ls_0.json): name, feed text as the old text,
 *                  feed params as old attributes (RU; UK from the GI dictionaries, else RU only) - match.py, facts.py and build.py
 *                  treat them like the existing cards.
 *   new_skipped.tsv, new_category_todo.tsv
 * gi_enrich.php plan/apply creates the cards from content.json ("create", content.py) in the same transaction as their content.
 */
require_once __DIR__ . '/../lib/import_common.php';
require_once __DIR__ . '/../lib/name_quotes.php';
mb_internal_encoding('UTF-8');
ini_set('memory_limit', '3072M');
define('RATE', 45.0);
$TR = dirname(__DIR__, 2) . '/html/system/library/seo_url_generator/translit/';
require $TR . 'ukr.php';
require $TR . 'rus.php';

function parse_feed($file) {
    $r = new XMLReader(); if (!$r->open($file, null, LIBXML_NONET | LIBXML_PARSEHUGE)) fail("cannot open $file");
    $out = array(); $cats = array();
    while ($r->read()) {
        if ($r->nodeType != XMLReader::ELEMENT) continue;
        if ($r->name == 'category') { $x = simplexml_load_string($r->readOuterXml()); $cats[(string)$x['id']] = trim((string)$x); continue; }
        if ($r->name != 'offer') continue;
        $x = simplexml_load_string($r->readOuterXml(), null, LIBXML_NONET | LIBXML_PARSEHUGE | LIBXML_NOCDATA);
        $code = trim((string)$x->vendorCode); if ($code === '' || isset($out[$code])) continue;   // several offers of one code: the first
        $p = array(); foreach ($x->param as $q) $p[] = array('name' => trim((string)$q['name']), 'unit' => trim((string)$q['unit']), 'value' => trim((string)$q));
        $out[$code] = array('name_ru' => trim((string)$x->name), 'name_uk' => trim((string)$x->name_ua), 'vendor' => trim((string)$x->vendor),
            'category' => (string)$x->categoryId, 'desc_ru' => (string)$x->description, 'desc_uk' => (string)$x->description_ua, 'params' => $p);
    }
    foreach ($out as $c => $o) $out[$c]['category_name'] = isset($cats[$o['category']]) ? $cats[$o['category']] : $o['category'];
    return $out;
}
function parse_csv($file) {
    $f = fopen($file, 'r'); if (!$f) fail("cannot open $file");
    $h = fgetcsv($f, 0, ';'); if ($h !== array('sku', 'price', 'stock', 'purchase', 'vat')) fail('unexpected CSV header: ' . implode(';', (array)$h));
    $out = array(); while ($r = fgetcsv($f, 0, ';')) if (count($r) >= 4) $out[(string)$r[0]] = array('price' => (float)$r[1], 'stock' => (int)$r[2], 'purchase' => (float)$r[3]);
    return $out;
}
/** article for duplicate search: upper case, Cyrillic look-alikes folded to Latin, only letters and digits */
function norm_code($s) {
    $s = mb_strtoupper(html_entity_decode($s, ENT_QUOTES, 'UTF-8'));
    $s = strtr($s, array('А' => 'A', 'В' => 'B', 'С' => 'C', 'Е' => 'E', 'Н' => 'H', 'К' => 'K', 'М' => 'M', 'О' => 'O', 'Р' => 'P', 'Т' => 'T', 'Х' => 'X', 'З' => '3', 'І' => 'I', 'У' => 'Y'));
    return preg_replace('/[^A-Z0-9\x{0400}-\x{04FF}]/u', '', $s);
}
function gi_codes($m) {   // normalised GI code -> "pid upc" of a DB (GI-, 1GI-, 1-GI-, comma lists)
    $o = array();
    foreach (rows($m, "SELECT product_id, upc FROM oc_product WHERE upc LIKE '%GI-%'") as $r)
        foreach (explode(',', $r['upc']) as $t) if (preg_match('/^(?:1-?)?GI-(.+)$/i', trim($t), $x)) $o[norm_code($x[1])] = $r['product_id'] . ' ' . trim($t);
    return $o;
}
function token_index($m) {   // tokens of names, upc, model, mpn of every product -> product_id
    $idx = array();
    $add = function ($s, $pid) use (&$idx) { foreach (preg_split('/[\s,;()"\/]+/u', html_entity_decode((string)$s, ENT_QUOTES, 'UTF-8')) as $t) { $n = norm_code($t); if (mb_strlen($n) >= 5 && !isset($idx[$n])) $idx[$n] = $pid; } };
    foreach (rows($m, "SELECT product_id, upc, model, mpn FROM oc_product") as $r) {
        foreach (explode(',', $r['upc']) as $t) $add(preg_replace('/^(?:1-?)?[A-Za-z]{1,5}-/', '', trim($t)), $r['product_id']);
        $add($r['upc'], $r['product_id']); $add($r['model'], $r['product_id']); $add($r['mpn'], $r['product_id']);
    }
    foreach (rows($m, "SELECT product_id, name FROM oc_product_description") as $r) $add($r['name'], $r['product_id']);
    return $idx;
}
function slug($name, $fn) { return trim(preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($fn(html_entity_decode($name, ENT_QUOTES, 'UTF-8')))), '-'); }
/** UK attribute value of a RU feed value: scripts/gi_attr_value_uk.tsv (ru<TAB>uk), exact then case and yo/e folded; '' when unknown */
function uk_value($ru) {
    static $D = null, $DL = null; $fold = function ($s) { return str_replace('ё', 'е', mb_strtolower(trim($s))); };
    if ($D === null) { $D = $DL = array(); foreach (array_slice(file(__DIR__ . '/../gi_attr_value_uk.tsv', FILE_IGNORE_NEW_LINES), 1) as $l) { $c = explode("\t", $l); if (count($c) < 2 || $c[1] === '') continue; $D[$c[0]] = $c[1]; $DL[$fold($c[0])] = $c[1]; } }
    if (!preg_match('/\p{Cyrillic}/u', $ru)) return $ru;
    if (isset($D[$ru])) return $D[$ru];
    return isset($DL[$fold($ru)]) ? $DL[$fold($ru)] : '';
}

$o = opts(); if ((isset($argv[1]) ? $argv[1] : '') !== 'candidates') fail('usage: new.php candidates --work=<dir> --feed= --csv= --prod-config= --dev-config= [--categories=]');
$W = rtrim(need($o, 'work'), '/'); if (!is_dir($W)) fail("no $W");
$feed = parse_feed(need($o, 'feed')); $csv = parse_csv(need($o, 'csv'));
$map = isset($o['categories']) ? json_decode(file_get_contents($o['categories']), true) : array(); if (!is_array($map)) fail('categories: bad JSON');
$prod = db_connect(need($o, 'prod-config'), true); $dev = db_connect(need($o, 'dev-config'), true);
say('feed ' . count($feed) . ', csv ' . count($csv) . '; indexing both DBs...');
$gi = gi_codes($prod) + gi_codes($dev); $tok = array('prod' => token_index($prod), 'ls' => token_index($dev));
// category vote: existing GI cards of prod by the feed category of their article
$vote = array();
foreach (rows($prod, "SELECT p.upc, pc.category_id FROM oc_product p JOIN oc_product_to_category pc ON pc.product_id=p.product_id JOIN oc_category c ON c.category_id=pc.category_id AND c.status=1 WHERE p.upc LIKE 'GI-%'") as $r) {
    $code = substr($r['upc'], 3); if (isset($feed[$code])) { $fc = $feed[$code]['category_name']; $vote[$fc][$r['category_id']] = (isset($vote[$fc][$r['category_id']]) ? $vote[$fc][$r['category_id']] : 0) + 1; } }
foreach ($vote as $fc => $v) arsort($vote[$fc]);
$cat = array(); foreach (array('prod' => $prod, 'ls' => $dev) as $env => $m) foreach (rows($m, "SELECT c.category_id, c.status, d.language_id, d.name FROM oc_category c JOIN oc_category_description d ON d.category_id=c.category_id") as $r) $cat[$env][(int)$r['category_id']][(int)$r['language_id']] = array(oc_plain($r['name']), (int)$r['status']);
$kw = array(); foreach (array($prod, $dev) as $m) foreach (rows($m, "SELECT keyword FROM oc_seo_url") as $r) $kw[mb_strtolower($r['keyword'])] = 1;
$ANAME = array(); foreach (rows($dev, "SELECT r.name ru, u.name uk FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3
                   LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=r.attribute_id WHERE r.language_id=2 ORDER BY COALESCE(c.n,0) DESC") as $r) { $k = mb_strtolower(oc_plain($r['ru'])); if (!isset($ANAME[$k])) $ANAME[$k] = oc_plain($r['uk']); }
$UKN = json_decode(file_get_contents(__DIR__ . '/../gi_attr_uk.json'), true);
$pid = 1 + max((int)rows($prod, "SELECT MAX(product_id) x FROM oc_product")[0]['x'], (int)rows($dev, "SELECT MAX(product_id) x FROM oc_product")[0]['x']);
$skuq = "SELECT MAX(CAST(sku AS UNSIGNED)) x FROM oc_product WHERE sku REGEXP '^[0-9]+$' AND CAST(sku AS UNSIGNED) < 100000";
$sku = 1 + max((int)rows($prod, $skuq)[0]['x'], (int)rows($dev, $skuq)[0]['x']);

$NEW = array(); $DUMP = array(); $skip = array(); $todo = array();
foreach ($feed as $code => $f) {
    $code = (string)$code; if (!isset($csv[$code])) continue;            // not in stock at the supplier today: not a candidate
    $nc = norm_code($code); $why = '';
    if (isset($gi[$nc])) continue;                                         // an existing card
    foreach ($tok as $env => $t) if (mb_strlen($nc) >= 5 && isset($t[$nc])) { $why = "article in $env product #" . $t[$nc] . ' (name, upc, model or mpn)'; break; }
    if (!$why && mb_strlen($nc) >= 4) foreach ($gi as $gc => $info) if ($gc !== $nc && strpos($gc, $nc) !== false) { $why = "inside the GI code of #$info: a variant or a duplicate"; break; }
    if ($why) { $skip[] = array($code, $f['vendor'], $f['name_ru'], $why); continue; }
    $fc = $f['category_name']; $c = 0; $src = '';
    if (isset($map[$fc]) && (int)$map[$fc] > 0) { $c = (int)$map[$fc]; $src = 'map'; }
    elseif (!empty($vote[$fc]) && reset($vote[$fc]) / array_sum($vote[$fc]) >= 0.7) { $c = (int)key($vote[$fc]); $src = 'vote ' . reset($vote[$fc]) . '/' . array_sum($vote[$fc]); }
    if (!$c) { $todo[$fc][] = $code; $skip[] = array($code, $f['vendor'], $f['name_ru'], "no category for the feed category \"$fc\""); continue; }
    foreach (array('prod', 'ls') as $env) if (empty($cat[$env][$c][3]) || !$cat[$env][$c][3][1]) { $skip[] = array($code, $f['vendor'], $f['name_ru'], "category $c missing or disabled on $env"); continue 2; }
    $sp1 = function ($x) { return trim(preg_replace('/\s+/u', ' ', $x)); };   // feed names carry double spaces
    $name = array(2 => mb_substr($sp1(fix_name_quotes($f['name_ru'])), 0, 255), 3 => mb_substr($sp1(fix_name_quotes($f['name_uk'] !== '' ? $f['name_uk'] : $f['name_ru'])), 0, 255));
    $keys = array();
    foreach (array(3 => 'sug_translit_ukr', 2 => 'sug_translit_rus') as $l => $fn) {
        $k = mb_substr(slug($name[$l], $fn), 0, 250); if ($k === '') $k = 'gi-' . mb_strtolower(preg_replace('/[^A-Za-z0-9]+/', '-', $code));
        if ($l == 2 && $k === $keys[3]) { $keys[2] = $k; continue; }
        $b = $k; for ($i = 2; isset($kw[$k]); $i++) $k = "$b-$i"; $kw[$k] = 1; $keys[$l] = $k;
    }
    $cn = array(2 => isset($cat['prod'][$c][2]) ? $cat['prod'][$c][2][0] : $cat['prod'][$c][3][0], 3 => $cat['prod'][$c][3][0]);
    $p = $pid++;
    $NEW[$p] = array('code' => $code, 'upc' => 'GI-' . $code, 'sku' => (string)$sku++, 'price' => round($csv[$code]['price'] / RATE, 4), 'price_uah' => $csv[$code]['price'],
        'quantity' => $csv[$code]['stock'], 'cost_price' => $csv[$code]['purchase'], 'category_id' => $c, 'category_src' => $src, 'category' => $cn,
        'name' => $name, 'keyword' => $keys, 'feed_vendor' => $f['vendor'],
        // stored meta (the shop shows the SeoFormulas text for products, default_meta=0); the owner's wording
        'meta_title' => array(2 => mb_substr("$name[2] - купить в Киеве и по всей Украине", 0, 255), 3 => mb_substr("$name[3] - купити у Києві та в усій Україні", 0, 255)),
        'meta_description' => array(2 => mb_substr("$name[2] по лучшей цене. $cn[2]. ✈ Доставка в Киев и по всей Украине. Гарантия", 0, 255),
                                    3 => mb_substr("$name[3] за найкращою ціною. $cn[3]. ✈ Доставка до Києва та по всій Україні. Гарантія", 0, 255)));
    // feed params as the old attributes of the card (aid < 0: no DB id); UK name and value from the GI dictionaries
    $attrs = array(); $aid = 0; $seen = array();
    foreach ($f['params'] as $q) { if ($q['name'] === '' || $q['value'] === '') continue;
        $n = $q['name'] . ($q['unit'] !== '' ? ', ' . mb_strtolower($q['unit']) : ''); if (isset($seen[mb_strtolower($n)])) continue; $seen[mb_strtolower($n)] = 1;
        $v = fix_name_quotes($q['value']); $aid--; $attrs[] = array($aid, 2, $n, $v);
        $un = isset($UKN[$n]) ? $UKN[$n] : (isset($ANAME[mb_strtolower($n)]) ? $ANAME[mb_strtolower($n)] : ''); $uv = uk_value($v);
        if ($un !== '' && $uv !== '') $attrs[] = array($aid, 3, $un, $uv); }
    $DUMP[$p] = array('status' => '1', 'upc' => 'GI-' . $code, 'sku' => $NEW[$p]['sku'], 'brand' => $f['vendor'], 'name' => $name,
        'desc' => array(2 => htmlspecialchars($f['desc_ru'], ENT_QUOTES, 'UTF-8'), 3 => htmlspecialchars($f['desc_uk'] !== '' ? $f['desc_uk'] : $f['desc_ru'], ENT_QUOTES, 'UTF-8')),
        'attrs' => $attrs, 'new' => 1);
}
file_put_contents("$W/new.json", json_encode($NEW, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
file_put_contents("$W/dump_new.json", json_encode($DUMP, JSON_UNESCAPED_UNICODE));
$h = fopen("$W/new_skipped.tsv", 'w'); foreach ($skip as $s) fwrite($h, implode("\t", $s) . "\n"); fclose($h);
$h = fopen("$W/new_category_todo.tsv", 'w');
foreach ($todo as $fc => $codes) { $v = array(); foreach (isset($vote[$fc]) ? array_slice($vote[$fc], 0, 3, true) : array() as $cid => $n) $v[] = "$cid " . $cat['prod'][$cid][2][0] . ": $n";
    fwrite($h, "$fc\t" . count($codes) . "\t" . implode(' | ', $v) . "\t" . implode(' ', array_slice($codes, 0, 5)) . "\n"); }
fclose($h);
say('new cards ' . count($NEW) . ($NEW ? ' (product_id ' . min(array_keys($NEW)) . '..' . max(array_keys($NEW)) . ')' : '') . ', skipped ' . count($skip) . ', feed categories without a category ' . count($todo));
