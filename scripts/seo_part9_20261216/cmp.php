<?php
// Read-only field-level comparison ls vs prod for blog and category descriptions.
function conn($cfg, $ro) {
    $src = file_get_contents($cfg);
    preg_match_all("/define\('(DB_[A-Z]+)',\s*'([^']*)'\)/", $src, $m);
    $c = array_combine($m[1], $m[2]);
    $db = new mysqli($c['DB_HOSTNAME'], $c['DB_USERNAME'], $c['DB_PASSWORD'], $c['DB_DATABASE'], (int)($c['DB_PORT'] ?? 3306));
    $db->set_charset('utf8mb4');
    if ($ro) $db->query('SET SESSION TRANSACTION READ ONLY');
    return $db;
}
$ls = conn('/var/www/ls.radio-shop.com.ua/html/config.php', true);
$pr = conn('/var/www/radio-shop.com.ua/html/config.php', true);
function rows($db, $sql, $key) { $o = []; $r = $db->query($sql); while ($x = $r->fetch_assoc()) $o[$x[$key[0]].'/'.$x[$key[1]]] = $x; return $o; }
$norm = function ($s) { $s = html_entity_decode($s, ENT_QUOTES, 'UTF-8'); return str_replace(['https://radio-shop.com.ua/image/', 'http://radio-shop.com.ua/image/'], '/image/', $s); };
$sets = [
  'blog' => ["select * from oc_oct_blogarticle_description", ['blogarticle_id','language_id']],
  'cat'  => ["select * from oc_category_description", ['category_id','language_id']],
];
foreach ($sets as $name => [$sql, $key]) {
    $a = rows($ls, $sql, $key); $b = rows($pr, $sql, $key);
    $stat = []; $ids = [];
    foreach ($a as $k => $ra) {
        if (!isset($b[$k])) continue;
        foreach ($ra as $f => $v) {
            if (!array_key_exists($f, $b[$k])) continue;
            if ($v === $b[$k][$f]) continue;
            $kind = ($norm((string)$v) === $norm((string)$b[$k][$f])) ? 'img-url-only' : 'real';
            $stat["$f:$kind"] = ($stat["$f:$kind"] ?? 0) + 1;
            if ($kind === 'real') $ids[$f][] = $k . ' ls=' . mb_strlen((string)$v) . ' prod=' . mb_strlen((string)$b[$k][$f]);
        }
    }
    echo "== $name\n"; ksort($stat); foreach ($stat as $s => $n) echo "  $s $n\n";
    foreach ($ids as $f => $l) echo "  REAL $f: " . implode('; ', array_slice($l, 0, 40)) . "\n";
}
