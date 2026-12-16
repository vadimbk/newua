<?php
// List every occurrence of a broken link: source row, full href, anchor text.
require '/var/www/ls.radio-shop.com.ua/html/config.php';
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$bad = array_flip(array_filter(array_map('trim', file($argv[1]))));
$src = [
  'category' => "select 'category', category_id, language_id, description from oc_category_description",
  'blog'     => "select 'blog', blogarticle_id, language_id, description from oc_oct_blogarticle_description",
  'info'     => "select 'info', information_id, language_id, description from oc_information_description",
  'product'  => "select 'product', d.product_id, d.language_id, d.description from oc_product_description d join oc_product p on p.product_id=d.product_id and p.status=1",
];
foreach ($src as $sql) {
  $r = $db->query($sql);
  while ($x = $r->fetch_row()) {
    $h = html_entity_decode(html_entity_decode((string)$x[3], ENT_QUOTES, 'UTF-8'), ENT_QUOTES, 'UTF-8');
    if (!preg_match_all('~<a\b[^>]*href\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a>~is', $h, $m, PREG_SET_ORDER)) continue;
    foreach ($m as $a) {
      $u = trim($a[1]);
      if (!preg_match('~^(https?://(www\.)?(ls\.)?radio-shop\.com\.ua)?(/[^?#]*)~i', $u, $p) && !preg_match('~^(//radio-shop\.com\.ua)(/[^?#]*)~i', $u, $p)) continue;
      $path = rawurldecode(end($p));
      $key = isset($bad[$path]) ? $path : (isset($bad['//radio-shop.com.ua' . $path]) ? '//radio-shop.com.ua' . $path : null);
      if (preg_match('~^//radio-shop\.com\.ua~', $u)) $key = isset($bad[rawurldecode(preg_replace('~[?#].*$~', '', $u))]) ? rawurldecode(preg_replace('~[?#].*$~', '', $u)) : $key;
      if ($key === null) continue;
      $text = trim(preg_replace('~\s+~u', ' ', strip_tags($a[2])));
      echo implode("\t", [$x[0], $x[1], $x[2], $key, $u, mb_substr($text, 0, 80)]), "\n";
    }
  }
}
