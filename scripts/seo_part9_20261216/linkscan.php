<?php
// Collect internal links from texts and menus; resolve each by seo_url keyword; print unresolved with where they occur.
require '/var/www/ls.radio-shop.com.ua/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$kw = [];
$r = $db->query("select keyword from oc_seo_url"); while ($x = $r->fetch_row()) $kw[mb_strtolower($x[0])] = 1;
$sources = [
  'category'    => "select concat('category ',category_id,'/',language_id), description from oc_category_description",
  'blog'        => "select concat('blog ',blogarticle_id,'/',language_id), description from oc_oct_blogarticle_description",
  'information' => "select concat('info ',information_id,'/',language_id), description from oc_information_description",
  'product'     => "select concat('product ',d.product_id,'/',d.language_id), d.description from oc_product_description d join oc_product p on p.product_id=d.product_id and p.status=1",
  'megamenu'    => "select concat('megamenu ',megamenu_id,'/',language_id), concat(ifnull(link,''),' ',ifnull(description,'')) from oc_oct_megamenu_description",
];
$links = [];
foreach ($sources as $name => $sql) {
  $r = @$db->query($sql); if (!$r) { fwrite(STDERR, "skip $name: {$db->error}\n"); continue; }
  while ($x = $r->fetch_row()) {
    $h = html_entity_decode(html_entity_decode((string)$x[1], ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8');
    if (!preg_match_all('~href\s*=\s*["\']([^"\']+)["\']~i', $h, $m)) {
      if ($name === 'megamenu' && preg_match('~^(https?://|/)\S+~', trim($h), $mm)) $m = [1 => [$mm[0]]]; else continue;
    }
    foreach ($m[1] as $u) {
      $u = trim($u);
      if (!preg_match('~^(https?://(www\.)?(ls\.)?radio-shop\.com\.ua)?(/[^?#]*)~i', $u, $p)) continue;
      if (preg_match('~^https?://~i', $u) && !preg_match('~radio-shop\.com\.ua~i', $u)) continue;
      $path = rawurldecode($p[4]);
      if (preg_match('~^/(image|catalog/view|index\.php|admin)~', $path) || $path === '/' || $path === '/uk' || $path === '/uk/') continue;
      $links[$path][] = $x[0];
    }
  }
}
$bad = 0;
foreach ($links as $path => $where) {
  $segs = array_values(array_filter(explode('/', trim($path, '/')), fn($s) => $s !== ''));
  if ($segs && $segs[0] === 'uk') array_shift($segs);
  $last = mb_strtolower(end($segs) ?: '');
  if ($last === '' || isset($kw[$last])) continue;
  $bad++;
  echo $path, "\t", count($where), "\t", implode(', ', array_slice(array_unique($where), 0, 6)), "\n";
}
fwrite(STDERR, "unique internal paths: " . count($links) . ", unresolved by keyword: $bad\n");
