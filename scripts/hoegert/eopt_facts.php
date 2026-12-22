<?php
/** eopt_facts.php <work dir> <shard> <shards>: eopt/*.html.gz -> eopt_<shard>.json, "<uk|ru>_<slug>" -> {name, desc (html), feats [[name, [values]]], crumbs, images}. lsphp74 */
chdir($argv[1]); array_shift($argv); ini_set('memory_limit', '1500M'); $O = array(); $L = glob('eopt/*.html.gz'); sort($L); libxml_use_internal_errors(true);
$ws = function ($s) { return trim(preg_replace('/[\s\x{00A0}\x{200B}]+/u', ' ', $s)); };
foreach ($L as $i => $f) {
    if ($i % (int)$argv[2] != (int)$argv[1]) continue;
    $h = gzdecode(file_get_contents($f)); $d = new DOMDocument(); $d->loadHTML('<?xml encoding="UTF-8">' . $h); libxml_clear_errors(); $x = new DOMXPath($d); $F = array();
    foreach ($x->query('//div[@id="features"]//ul[contains(@class,"features_tab")]/li') as $li) {
        $n = $x->query('.//span[contains(@class,"features_name")]', $li); $v = $x->query('.//div[contains(concat(" ", normalize-space(@class), " "), " features_value ")]', $li); if (!$n->length || !$v->length) continue;
        $it = array(); foreach ($x->query('.//*[contains(@class,"features_value_item")]', $v->item(0)) as $t) if ($ws($t->textContent) !== '') $it[] = $ws($t->textContent);
        $F[] = array($ws($n->item(0)->textContent), $it ?: array($ws($v->item(0)->textContent)));
    }
    $e = $x->query('//div[@id="description"]//div[contains(@class,"tab_product_pad_top")]'); $t = ''; if ($e->length) foreach ($e->item(0)->childNodes as $c) $t .= $d->saveHTML($c);
    $cr = array(); foreach ($x->query('//*[@itemtype="https://schema.org/BreadcrumbList"]//*[@itemprop="name"]') as $c) $cr[] = $ws($c->textContent);
    // kit table of a set ("Комплектація" tab): article, EAN, name, quantity of each part, as eopt ships it
    $kit = array(); foreach ($x->query('//div[@id="equipment"]//ul[contains(@class,"equipment") and not(contains(@class,"equipment_name_wrapper"))]/li[contains(@class,"equipment_desc")]') as $li) {
        $v = array(); foreach ($x->query('./span[contains(@class,"equipment_value") and not(contains(@class,"equipment_value_img"))]', $li) as $c) $v[] = $ws($c->textContent); if ($v) $kit[] = $v; }
    preg_match_all('#files/products/([^"\s)]+?)\.1800x1800\.(\w+)#', $h, $im); $h1 = $x->query('//h1');
    $O[substr(basename($f), 0, -8)] = array('name' => $h1->length ? $ws($h1->item(0)->textContent) : '', 'desc' => trim($t), 'feats' => $F, 'crumbs' => array_slice($cr, 1, -1), 'kit' => $kit, 'images' => array_values(array_unique(array_map(function ($a, $b) { return "$a.1800x1800.$b"; }, $im[1], $im[2]))));
}
file_put_contents("eopt_$argv[1].json", json_encode($O, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE)); echo count($O), " pages\n";
