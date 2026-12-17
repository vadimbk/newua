<?php
// Add missing SEO keywords for active blog articles (UK from the UK name, RU from the RU name).
// Usage: lsphp74 seo_keywords.php <config.php> <out.tsv> [--skip=ID/LANG,...] [--set=ID/LANG:keyword,...] [--apply]
// Dry run writes proposals to out.tsv (id, lang, keyword, name). --apply inserts them in one transaction.
[$_, $cfg, $out] = $argv; $apply = in_array('--apply', $argv, true);
$skip = []; $set = [];
foreach ($argv as $a) {
  if (strpos($a, '--skip=') === 0) foreach (explode(',', substr($a, 7)) as $k) $skip[$k] = 1;
  if (strpos($a, '--set=') === 0) foreach (explode(',', substr($a, 6)) as $kv) { [$k, $v] = explode(':', $kv, 2); $set[$k] = $v; }
}
require $cfg;
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$apos = ["'" => '', "\u{02BC}" => '', "\u{2019}" => ''];
$uk = $apos + ['а'=>'a','б'=>'b','в'=>'v','г'=>'g','ґ'=>'g','д'=>'d','е'=>'e','є'=>'ye','ж'=>'zh','з'=>'z','и'=>'y','і'=>'i','ї'=>'yi','й'=>'y','к'=>'k','л'=>'l','м'=>'m','н'=>'n','о'=>'o','п'=>'p','р'=>'r','с'=>'s','т'=>'t','у'=>'u','ф'=>'f','х'=>'h','ц'=>'c','ч'=>'ch','ш'=>'sh','щ'=>'shch','ь'=>'','ю'=>'yu','я'=>'ya',
       'ы'=>'y','э'=>'e','ё'=>'e','ъ'=>''];
$ru = $apos + ['а'=>'a','б'=>'b','в'=>'v','г'=>'g','д'=>'d','е'=>'e','ё'=>'e','ж'=>'zh','з'=>'z','и'=>'i','й'=>'j','к'=>'k','л'=>'l','м'=>'m','н'=>'n','о'=>'o','п'=>'p','р'=>'r','с'=>'s','т'=>'t','у'=>'u','ф'=>'f','х'=>'h','ц'=>'c','ч'=>'ch','ш'=>'sh','щ'=>'shh','ъ'=>'','ы'=>'y','ь'=>'','э'=>'e','ю'=>'yu','я'=>'ya',
       'і'=>'i','ї'=>'yi','є'=>'e','ґ'=>'g'];
function slug($s, $map) {
  $s = mb_strtolower(html_entity_decode($s, ENT_QUOTES, 'UTF-8'));
  $s = strtr($s, $map);
  $s = preg_replace('~[^a-z0-9]+~', '-', $s); $s = trim($s, '-');
  if (strlen($s) > 80) { $s = substr($s, 0, 81); $s = substr($s, 0, strrpos($s, '-')); }
  return $s;
}
$taken = []; $r = $db->query("select lower(keyword) from oc_seo_url"); while ($x = $r->fetch_row()) $taken[$x[0]] = 1;
$ht = @file_get_contents(dirname($cfg) . '/.htaccess') ?: '';
$rows = []; $problems = [];
$r = $db->query("select a.blogarticle_id id, d.language_id l, d.name from oc_oct_blogarticle a join oc_oct_blogarticle_description d using(blogarticle_id)
  where a.status=1 and not exists (select 1 from oc_seo_url s where s.query=concat('blogarticle_id=',a.blogarticle_id) and s.language_id=d.language_id) order by 1,2");
while ($x = $r->fetch_assoc()) {
  $key = $x['id'] . '/' . $x['l'];
  if (isset($skip[$key])) { $problems[] = "skipped $key"; continue; }
  $k = $set[$key] ?? slug($x['name'], $x['l'] == 3 ? $uk : $ru);
  if ($k === '') { $problems[] = "empty slug {$x['id']}/{$x['l']}"; continue; }
  $base = $k; $i = 2; while (isset($taken[$k])) $k = $base . '-' . $i++;
  if ($k !== $base) $problems[] = "suffix added: {$x['id']}/{$x['l']} $k";
  if (preg_match('~[\s/^]' . preg_quote($k, '~') . '(\$|\s|/)~', $ht)) $problems[] = "keyword appears in .htaccess: $k";
  $taken[$k] = 1;
  $rows[] = [$x['id'], $x['l'], $k, $x['name']];
}
$fh = fopen($out, 'w'); foreach ($rows as $row) fwrite($fh, implode("\t", $row) . "\n"); fclose($fh);
echo count($rows), " keywords proposed -> $out\n"; foreach ($problems as $p) echo "NOTE: $p\n";
if (!$apply) { echo "dry run\n"; exit; }
$db->begin_transaction();
try {
  $st = $db->prepare("insert into oc_seo_url (store_id, language_id, query, keyword) values (0, ?, ?, ?)");
  foreach ($rows as [$id, $l, $k]) { $q = "blogarticle_id=$id"; $st->bind_param('iss', $l, $q, $k); $st->execute(); if ($st->affected_rows !== 1) throw new RuntimeException("insert failed $id/$l"); }
  $db->commit(); echo "applied ", count($rows), "\n";
} catch (Throwable $e) { $db->rollback(); echo "ROLLBACK: ", $e->getMessage(), "\n"; exit(1); }
