<?php
// LSCache entries made stale by brand URL changes: pages linking index.php?...manufacturer_id=<id> of the given brands,
// pages tagged M_<id> of those brands, and pages tagged P_<id> of the given products. Without "delete" it only counts.
// Usage: lsphp74 lscache_brands.php <cache root> <brand ids,> <product ids,|-> [delete]
[$_, $root, $b, $p] = $argv; $del = ($argv[4] ?? '') == 'delete';
$re = '/manufacturer_id=(' . str_replace(',', '|', $b) . ')(?!\d)|\bM_(' . str_replace(',', '|', $b) . ')(?!\d)' . ($p != '-' ? '|\bP_(' . str_replace(',', '|', $p) . ')(?!\d)' : '') . '/';
$n = $hit = 0;
foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($root, FilesystemIterator::SKIP_DOTS)) as $f) {
	if (!$f->isFile()) continue; $d = @file_get_contents($f->getPathname()); if ($d === false || substr($d, 0, 4) != 'LSCH') continue; $n++;
	$s = $d; if (($q = strpos($d, "\x1f\x8b\x08")) !== false) { $u = @gzdecode(substr($d, $q)); if ($u !== false) $s .= $u; }
	if (preg_match($re, $s)) { $hit++; if ($del) unlink($f->getPathname()); }
}
echo "entries $n, stale $hit", $del ? " deleted" : "", "\n";
