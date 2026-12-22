<?php
// Brands without a RU (2) or UK (3) SEO keyword get one, so their pages and sitemap entries are not index.php?route=...
// Keyword: the brand's existing RU keyword, else the name transliterated (as most brands, the same keyword in both languages).
// Usage: lsphp74 brand_seo_kw.php <site root> plan|apply|rollback <journal.json> [--skip=id,id]
$root = $argv[1]; $mode = $argv[2]; $jf = $argv[3];
$skip = [];
foreach ($argv as $a) if (strpos($a, '--skip=') === 0) $skip = array_map('intval', explode(',', substr($a, 7)));
require "$root/html/config.php";
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $m->set_charset('utf8mb4');
echo DB_DATABASE, " $mode\n";
if ($mode == 'rollback') {
	$j = json_decode(file_get_contents($jf), true); $n = 0;
	foreach ($j as $row) { $m->query("DELETE FROM oc_seo_url WHERE seo_url_id=" . (int)$row['seo_url_id'] . " AND query='" . $m->real_escape_string($row['query']) . "'"); $n += $m->affected_rows; }
	echo "deleted $n\n"; exit;
}
$tr = ['а'=>'a','б'=>'b','в'=>'v','г'=>'g','д'=>'d','е'=>'e','ё'=>'e','ж'=>'zh','з'=>'z','и'=>'i','й'=>'y','к'=>'k','л'=>'l','м'=>'m','н'=>'n','о'=>'o','п'=>'p','р'=>'r','с'=>'s','т'=>'t','у'=>'u','ф'=>'f','х'=>'h','ц'=>'c','ч'=>'ch','ш'=>'sh','щ'=>'sch','ъ'=>'','ы'=>'y','ь'=>'','э'=>'e','ю'=>'yu','я'=>'ya','і'=>'i','ї'=>'yi','є'=>'ye','ґ'=>'g'];
$r = $m->query("SELECT mf.manufacturer_id id, mf.name, ru.keyword ru, uk.keyword uk FROM oc_manufacturer mf
	LEFT JOIN oc_seo_url ru ON ru.query=CONCAT('manufacturer_id=',mf.manufacturer_id) AND ru.language_id=2 AND ru.store_id=0
	LEFT JOIN oc_seo_url uk ON uk.query=CONCAT('manufacturer_id=',mf.manufacturer_id) AND uk.language_id=3 AND uk.store_id=0
	WHERE ru.keyword IS NULL OR uk.keyword IS NULL ORDER BY mf.manufacturer_id");
$plan = []; $bad = 0;
while ($x = $r->fetch_assoc()) {
	if (in_array((int)$x['id'], $skip)) { echo "skip {$x['id']} {$x['name']}\n"; continue; }
	if ($x['ru'] !== null) $kw = $x['ru'];
	elseif ($x['uk'] !== null) $kw = $x['uk'];
	else {
		$n = strtr(mb_strtolower(html_entity_decode($x['name'], ENT_QUOTES, 'UTF-8')), $tr);
		$kw = trim(preg_replace('/[^a-z0-9]+/', '-', str_replace('.', '', $n)), '-');
	}
	$q = 'manufacturer_id=' . $x['id'];
	$c = $m->query("SELECT COUNT(*) FROM oc_seo_url WHERE keyword='" . $m->real_escape_string($kw) . "' AND query<>'$q'")->fetch_row()[0];
	if ($kw === '' || $c) { echo "CONFLICT {$x['id']} {$x['name']} $kw\n"; $bad++; continue; }
	foreach ([2 => 'ru', 3 => 'uk'] as $lid => $k) if ($x[$k] === null) $plan[] = ['query' => $q, 'language_id' => $lid, 'keyword' => $kw, 'name' => $x['name']];
}
foreach ($plan as $p) echo "{$p['query']}\t{$p['language_id']}\t{$p['keyword']}\t{$p['name']}\n";
echo count($plan), " rows, conflicts $bad\n";
if ($mode != 'apply') exit;
if ($bad) { echo "conflicts - nothing written\n"; exit(1); }
if (file_exists($jf)) { echo "journal exists - nothing written\n"; exit(1); }
$done = [];
foreach ($plan as $p) {
	$m->query("INSERT INTO oc_seo_url SET store_id=0, language_id=" . (int)$p['language_id'] . ", query='" . $m->real_escape_string($p['query']) . "', keyword='" . $m->real_escape_string($p['keyword']) . "'");
	$p['seo_url_id'] = $m->insert_id; $done[] = $p;
}
file_put_contents($jf, json_encode($done, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
echo "inserted ", count($done), ", journal $jf\n";
