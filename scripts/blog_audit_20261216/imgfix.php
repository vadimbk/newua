<?php
// Replace or remove images in blog texts by a TSV map: old_src <TAB> new_src|REMOVE.
// Usage: lsphp74 imgfix.php <config.php> <map.tsv> [--apply]
require __DIR__ . '/lib.php';
[$_, $cfg, $mapFile] = $argv; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
$map = []; foreach (file($mapFile) as $l) { $c = explode("\t", rtrim($l, "\n")); if (count($c) >= 2) $map[$c[0]] = $c[1]; }
$hits = ['replaced' => 0, 'removed' => 0];
$st = blog_rewrite($db, function ($h) use ($map, &$hits) {
  return preg_replace_callback('~(<p>\s*)?(<a\b[^>]*>\s*)?<img\b[^>]*\bsrc="([^"]+)"[^>]*>(\s*</a>)?(\s*</p>)?~i', function ($m) use ($map, &$hits) {
    $src = $m[3]; if (!isset($map[$src])) return $m[0];
    if ($map[$src] === 'REMOVE') {
      $hits['removed']++;
      $p1 = $m[1] ?? ''; $p2 = $m[5] ?? '';
      return ($p1 !== '' && $p2 !== '') ? '' : $p1 . $p2;   // drop a <p> that only held the image
    }
    $hits['replaced']++;
    return str_replace('src="' . $src . '"', 'src="' . $map[$src] . '"', $m[0]);
  }, $h);
}, $apply);
echo $apply ? "APPLIED\n" : "DRY RUN\n"; print_r($st + $hits);
