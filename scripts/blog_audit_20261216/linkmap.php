<?php
// Replace exact internal hrefs in blog texts by a TSV map: old_href <TAB> new_href|UNLINK.
// Usage: lsphp74 linkmap.php <config.php> <map.tsv> [--apply]
require __DIR__ . '/lib.php';
[$_, $cfg, $mapFile] = $argv; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$map = []; foreach (file($mapFile) as $l) { $c = explode("\t", rtrim($l, "\n")); if (count($c) >= 2 && $c[0] !== $c[1]) $map[$c[0]] = $c[1]; }
$n = ['replaced' => 0, 'unlinked' => 0];
$st = blog_rewrite($db, function ($h) use ($map, &$n) {
  return preg_replace_callback('~<a href="([^"]*)">(.*?)</a>~s', function ($m) use ($map, &$n) {
    $k = html_entity_decode($m[1], ENT_QUOTES, 'UTF-8');
    if (!isset($map[$k])) return $m[0];
    if ($map[$k] === 'UNLINK') { $n['unlinked']++; return $m[2]; }
    $n['replaced']++; return '<a href="' . htmlspecialchars($map[$k], ENT_QUOTES, 'UTF-8') . '">' . $m[2] . '</a>';
  }, $h);
}, $apply, "blogarticle_id in (select blogarticle_id from oc_oct_blogarticle where status=1)");
echo $apply ? "APPLIED\n" : "DRY RUN\n"; print_r($st + $n);
