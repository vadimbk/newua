<?php
// Usage: lsc_by_url.php <cache root> <paths file> ; prints cache entry files whose URL key path (query stripped) is in the list
[$root, $list] = [$argv[1], $argv[2]];
$tag = strpos($root, '/ls.radio-shop') !== false ? '5201' : '60aa'; // LSCache tag prefix differs per site
$want = array_flip(array_filter(array_map('trim', file($list))));
$n = 0; $hit = 0;
$it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($root, FilesystemIterator::SKIP_DOTS));
foreach ($it as $f) {
  if (!$f->isFile()) continue; $n++;
  $h = fopen($f->getPathname(), 'rb'); $d = fread($h, 400); fclose($h);
  if (!preg_match('#(/[^\x00-\x1f]{0,150}?)' . $tag . '#', $d, $m)) continue;
  $p = explode('?', $m[1], 2)[0];
  if (isset($want[$p])) { $hit++; echo $f->getPathname(), "\n"; }
}
fwrite(STDERR, "scanned=$n found=$hit\n");
