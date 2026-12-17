<?php
// Fix internal links in blog texts: link to the page in the row's own language, unwrap links to disabled
// products/categories and placeholder links (about:blank).
// Usage: lsphp74 links.php <config.php> [--apply]
require __DIR__ . '/lib.php';
$cfg = $argv[1]; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$byKw = []; $byQuery = [];
$r = $db->query("select keyword, query, language_id from oc_seo_url where store_id=0");
while ($x = $r->fetch_row()) { $byKw[mb_strtolower($x[0])][] = [$x[1], (int)$x[2]]; $byQuery[$x[1]][(int)$x[2]] = $x[0]; }
$pOff = []; $r = $db->query("select product_id from oc_product where status=0"); while ($x = $r->fetch_row()) $pOff['product_id=' . $x[0]] = 1;
$cOff = []; $r = $db->query("select category_id from oc_category where status=0"); while ($x = $r->fetch_row()) $cOff['category_id=' . $x[0]] = 1;

$stat = ['lang_fixed' => 0, 'unlinked_disabled' => 0, 'unlinked_placeholder' => 0]; $log = [];
$fn = function ($html, $id, $lang) use ($byKw, $byQuery, $pOff, $cOff, &$stat, &$log) {
  return preg_replace_callback('~<a href="([^"]*)">(.*?)</a>~s', function ($m) use ($id, $lang, $byKw, $byQuery, $pOff, $cOff, &$stat, &$log) {
    $href = $m[1];
    if ($href === 'about:blank' || $href === '') { $stat['unlinked_placeholder']++; $log[] = "$id/$lang unlink placeholder"; return $m[2]; }
    if (!preg_match('~^/(?!image/)([^?#]*)(.*)$~', $href, $p)) return $m[0];
    $segs = array_values(array_filter(explode('/', $p[1]), 'strlen'));
    $isUk = $segs && $segs[0] === 'uk'; if ($isUk) array_shift($segs);
    if (!$segs) return $m[0];
    $first = mb_strtolower(rawurldecode($segs[0]));
    if (!isset($byKw[$first])) return $m[0];
    $query = $byKw[$first][0][0];
    foreach ($byKw[$first] as [$q, $l]) if ($l === $lang) $query = $q;
    if (strpos($query, '=') === false) return $m[0];   // service routes (search, blog list): both forms work, keep
    if (count($segs) === 1 && preg_match('~^(product_id|blogarticle_id)=~', $query) && $p[2] !== '') { $p[2] = ''; $segs[0] = rtrim($segs[0], '/'); }
    if (count($segs) === 1 && (isset($pOff[$query]) || isset($cOff[$query]))) { $stat['unlinked_disabled']++; $log[] = "$id/$lang unlink disabled $query $href"; return $m[2]; }
    $wantUk = ($lang === 3);
    if ($isUk === $wantUk && $p[2] === '' && preg_match('~[?]~', $href)) { $new = rtrim(strtok($href, '?'), '/'); $stat['lang_fixed']++; $log[] = "$id/$lang $href -> $new"; return '<a href="' . $new . '">' . $m[2] . '</a>'; }
    if ($isUk === $wantUk) {
      // right prefix, but is the first segment a keyword of this language?
      $ok = false; foreach ($byKw[$first] as [$q, $l]) if ($l === $lang) $ok = true;
      if ($ok) return $m[0];
    }
    $target = $byQuery[$query][$lang] ?? null;
    if ($target === null) return $m[0];
    $segs[0] = $target;
    $new = ($wantUk ? '/uk/' : '/') . implode('/', $segs) . $p[2];
    if ($new === $href) return $m[0];
    $stat['lang_fixed']++; $log[] = "$id/$lang $href -> $new";
    return '<a href="' . $new . '">' . $m[2] . '</a>';
  }, $html);
};
$st = blog_rewrite($db, $fn, $apply, "blogarticle_id in (select blogarticle_id from oc_oct_blogarticle where status=1)");
echo $apply ? "APPLIED\n" : "DRY RUN\n"; print_r($st + $stat); echo implode("\n", $log), "\n";
