<?php
// Read-only export of active blog articles for wave 1 (screening + SEO core). One JSON object per line:
// id, dates, views, names, keywords, current meta, plain text (H2/H3 marked with ##/###), linked/product-block products
// with status and stock, and model-like tokens from the text that match no product name, model or SKU in the catalog.
// Usage: lsphp74 export_articles.php <config.php> > articles.jsonl
require __DIR__ . '/lib.php';
$db = blog_db($argv[1]);
$db->query("SET SESSION TRANSACTION READ ONLY");
$kw = []; $r = $db->query("select keyword, query from oc_seo_url"); while ($x = $r->fetch_row()) $kw[mb_strtolower($x[0])] = $x[1];
$prod = []; $r = $db->query("select p.product_id, p.status, p.quantity, p.model, p.sku, d.name from oc_product p join oc_product_description d on d.product_id=p.product_id and d.language_id=2");
$hay = '';
while ($x = $r->fetch_assoc()) { $prod[$x['product_id']] = $x; $hay .= ' ' . mb_strtolower(html_entity_decode($x['name'], ENT_QUOTES, 'UTF-8') . ' ' . $x['model'] . ' ' . $x['sku']); }
$hayN = preg_replace('~[\s\-_./()]+~u', '', $hay);
$pb = []; $r = $db->query("select blogarticle_id, product_id from oc_oct_blogarticle_product_block order by sort_order"); while ($x = $r->fetch_row()) $pb[$x[0]][] = (int)$x[1];
$seo = []; $r = $db->query("select substring(query,16), language_id, keyword from oc_seo_url where query like 'blogarticle_id=%'"); while ($x = $r->fetch_row()) $seo[$x[0]][$x[1]] = $x[2];
$cat = []; $r = $db->query("select b.blogarticle_id, group_concat(c.name separator ', ') from oc_oct_blogarticle_to_category b join oc_oct_blogcategory_description c on c.blogcategory_id=b.blogcategory_id and c.language_id=2 group by 1"); while ($x = $r->fetch_row()) $cat[$x[0]] = $x[1];
$pinfo = function ($id) use ($prod) { $p = $prod[$id] ?? null; return $p ? ['id' => (int)$id, 'name' => html_entity_decode($p['name'], ENT_QUOTES, 'UTF-8'), 'active' => (int)$p['status'], 'qty' => (int)$p['quantity']] : ['id' => (int)$id, 'missing' => 1]; };
$r = $db->query("select a.blogarticle_id id, a.date_added, a.viewed, d.language_id l, d.name, d.meta_title, d.meta_description, d.description
  from oc_oct_blogarticle a join oc_oct_blogarticle_description d using(blogarticle_id) where a.status=1 order by a.blogarticle_id, d.language_id");
$rows = [];
while ($x = $r->fetch_assoc()) $rows[$x['id']][$x['l']] = $x;
foreach ($rows as $id => $ls) {
  $ru = $ls[2]; $html = blog_render($ru['description']);
  $t = preg_replace('~<h2[^>]*>(.*?)</h2>~si', "\n\n## $1\n", $html);
  $t = preg_replace('~<h3[^>]*>(.*?)</h3>~si', "\n\n### $1\n", $t);
  $t = preg_replace('~<li[^>]*>~i', "\n- ", $t);
  $t = preg_replace('~</(p|tr|table|ul|ol)>~i', "\n", $t);
  $t = preg_replace('~</t[dh]>~i', ' | ', $t);
  $t = preg_replace('~<div class="art-products"></div>~', "\n[PRODUCT BLOCK]\n", $t);
  $t = trim(preg_replace("~\n{3,}~", "\n\n", preg_replace('~[ \t]+~u', ' ', html_entity_decode(strip_tags($t), ENT_QUOTES, 'UTF-8'))));
  $linked = [];
  preg_match_all('~href="(/[^"]*)"~', $html, $m);
  foreach ($m[1] as $u) { $seg = array_values(array_filter(explode('/', strtok($u, '?')), 'strlen')); if (!$seg) continue; $q = $kw[mb_strtolower(end($seg))] ?? ''; if (preg_match('~^product_id=(\d+)$~', $q, $mm)) $linked[$mm[1]] = $pinfo($mm[1]); }
  preg_match_all('~\b(?=[A-Za-z0-9\-]*\d)(?=[A-Za-z0-9\-]*[A-Za-z])[A-Za-z0-9][A-Za-z0-9\-]{2,}\b~u', strip_tags($html), $mt);
  $unknown = [];
  foreach (array_unique($mt[0]) as $tok) {
    if (preg_match('~^\d+[a-z]{1,3}$~i', $tok) || preg_match('~^(USB|LED|SMD|AC|DC|IP\d+|M\d+|T\d+|\d+V|\d+W|\d+mm)$~i', $tok)) continue;
    $n = mb_strtolower(preg_replace('~[\-_]+~', '', $tok));
    if (strpos($hayN, $n) === false) $unknown[] = $tok;
  }
  echo json_encode([
    'id' => (int)$id, 'date' => substr($ru['date_added'], 0, 10), 'views' => (int)$ru['viewed'], 'blog_category' => $cat[$id] ?? '',
    'name_ru' => html_entity_decode($ru['name'], ENT_QUOTES, 'UTF-8'), 'name_uk' => isset($ls[3]) ? html_entity_decode($ls[3]['name'], ENT_QUOTES, 'UTF-8') : null,
    'url_ru' => isset($seo[$id][2]) ? '/' . $seo[$id][2] : null, 'url_uk' => isset($seo[$id][3]) ? '/uk/' . $seo[$id][3] : null,
    'meta_title_ru' => html_entity_decode($ru['meta_title'], ENT_QUOTES, 'UTF-8'), 'meta_description_ru' => html_entity_decode($ru['meta_description'], ENT_QUOTES, 'UTF-8'),
    'meta_title_uk' => isset($ls[3]) ? html_entity_decode($ls[3]['meta_title'], ENT_QUOTES, 'UTF-8') : null,
    'meta_description_uk' => isset($ls[3]) ? html_entity_decode($ls[3]['meta_description'], ENT_QUOTES, 'UTF-8') : null,
    'chars' => mb_strlen($t), 'text' => $t,
    'product_block' => array_map($pinfo, $pb[$id] ?? []), 'linked_products' => array_values($linked),
    'models_not_in_catalog' => array_values($unknown),
  ], JSON_UNESCAPED_UNICODE), "\n";
}
