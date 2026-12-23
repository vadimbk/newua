<?php
/**
 * new_create.php: content.json for gi_enrich.php plan/apply (the writer that creates cards with their content) from the new VIROK cards.
 * Read only on both DBs. lsphp74.
 *   new_create.php build --work=<W> --prod-config=<config.php> --dev-config=<config.php>
 * In <W>: cards.json (new_content.py build: code -> name, desc, attrs), new_facts.json (CSV price/stock/purchase, category_id),
 *         photos_final.json (code -> main, extra; optional).
 * Out <W>/content.json: product_id -> {desc, attrs, main, extra, create}: product_id and sku follow the maximum of both DBs (one id and
 * one sku on ls and on prod), upc V-<code>, price USD = CSV UAH / 45 and cost_price = CSV purchase in UAH (as the DMPRO profile of the
 * Virok CSV writes them), quantity = CSV stock, manufacturer VIROK, SEO keywords from the names (translit, unique on both DBs),
 * meta in the wording of gi_enrich/new.php. Also new_list.tsv (product_id, sku, code, category, price UAH, stock, RU name).
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/import_common.php';
mb_internal_encoding('UTF-8');
define('RATE', 45.0);
$TR = dirname(__DIR__, 2) . '/html/system/library/seo_url_generator/translit/';
require $TR . 'ukr.php';
require $TR . 'rus.php';
function slug($name, $fn) { return trim(preg_replace('/[^a-z0-9]+/', '-', mb_strtolower($fn(html_entity_decode($name, ENT_QUOTES, 'UTF-8')))), '-'); }
$o = opts(); $W = rtrim(need($o, 'work'), '/');
$C = json_decode(file_get_contents("$W/cards.json"), true); $F = json_decode(file_get_contents("$W/new_facts.json"), true); if (!$C || !$F) fail('cards.json / new_facts.json');
$PH = is_file("$W/photos_final.json") ? json_decode(file_get_contents("$W/photos_final.json"), true) : array();
$prod = db_connect(need($o, 'prod-config'), true); $dev = db_connect(need($o, 'dev-config'), true);
$kw = array(); foreach (array($prod, $dev) as $m) foreach (rows($m, "SELECT keyword FROM oc_seo_url") as $r) $kw[mb_strtolower($r['keyword'])] = 1;
$cat = array(); foreach (rows($prod, "SELECT category_id, language_id, name FROM oc_category_description") as $r) $cat[(int)$r['category_id']][(int)$r['language_id']] = oc_plain($r['name']);
foreach (array($prod, $dev) as $m) if (count(rows($m, "SELECT manufacturer_id FROM oc_manufacturer WHERE name='VIROK'")) !== 1) fail('manufacturer VIROK not unique on ' . $m->db_name);
$pid = 1 + max((int)rows($prod, "SELECT MAX(product_id) x FROM oc_product")[0]['x'], (int)rows($dev, "SELECT MAX(product_id) x FROM oc_product")[0]['x']);
$skuq = "SELECT MAX(CAST(sku AS UNSIGNED)) x FROM oc_product WHERE sku REGEXP '^[0-9]+$' AND CAST(sku AS UNSIGNED) < 100000";
$sku = 1 + max((int)rows($prod, $skuq)[0]['x'], (int)rows($dev, $skuq)[0]['x']);
$OUT = array(); $list = array("product_id\tsku\tcode\tcategory_id\tprice_uah\tstock\tname_ru");
ksort($C, SORT_STRING);
foreach ($C as $code => $c) {
    $f = $F[$code]; if (empty($f['csv'])) fail("$code: not in the CSV"); $cid = (int)$f['category_id']; if (!isset($cat[$cid][2])) fail("$code: category $cid");
    $name = array(2 => $c['name']['2'], 3 => $c['name']['3']); $keys = array();
    foreach (array(3 => 'sug_translit_ukr', 2 => 'sug_translit_rus') as $l => $fn) {
        $k = mb_substr(slug($name[$l], $fn), 0, 250); if ($k === '') $k = 'virok-' . mb_strtolower(preg_replace('/[^A-Za-z0-9]+/', '-', $code));
        $b = $k; for ($i = 2; isset($kw[$k]); $i++) $k = "$b-$i"; $kw[$k] = 1; $keys[$l] = $k;
    }
    $cn = array(2 => $cat[$cid][2], 3 => isset($cat[$cid][3]) ? $cat[$cid][3] : $cat[$cid][2]); $p = $pid++;
    $ph = isset($PH[$code]) ? $PH[$code] : array('main' => '', 'extra' => array());
    $OUT[$p] = array('desc' => $c['desc'], 'attrs' => $c['attrs'], 'main' => $ph['main'], 'extra' => $ph['extra'],
        'create' => array('code' => $code, 'upc' => 'V-' . $code, 'sku' => (string)$sku++, 'price' => round($f['csv']['price'] / RATE, 4), 'price_uah' => $f['csv']['price'],
            'quantity' => $f['csv']['stock'], 'cost_price' => $f['csv']['purchase'], 'category_id' => $cid, 'category' => $cn, 'manufacturer' => 'VIROK',
            'name' => $name, 'keyword' => $keys,
            'meta_title' => array(2 => mb_substr("$name[2] - купить в Киеве и по всей Украине", 0, 255), 3 => mb_substr("$name[3] - купити у Києві та в усій Україні", 0, 255)),
            'meta_description' => array(2 => mb_substr("$name[2] по лучшей цене. $cn[2]. ✈ Доставка в Киев и по всей Украине. Гарантия", 0, 255),
                                        3 => mb_substr("$name[3] за найкращою ціною. $cn[3]. ✈ Доставка до Києва та по всій Україні. Гарантія", 0, 255))));
    $list[] = implode("\t", array($p, $OUT[$p]['create']['sku'], $code, $cid, $f['csv']['price'], $f['csv']['stock'], $name[2]));
}
file_put_contents("$W/content.json", json_encode($OUT, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)); file_put_contents("$W/new_list.tsv", implode("\n", $list) . "\n");
say(count($OUT) . ' new cards, product_id ' . min(array_keys($OUT)) . '..' . max(array_keys($OUT)) . ', without a main photo ' . count(array_filter($OUT, function ($x) { return $x['main'] === ''; })));
