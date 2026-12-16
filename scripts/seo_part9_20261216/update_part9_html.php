<?php
// Re-write only description HTML of part 9 categories and the part 9 article (found by its keyword).
// Usage: lsphp74 update_part9_html.php <config.php> <build.json> [--apply]
[$_, $cfg, $buildFile] = $argv; $apply = in_array('--apply', $argv, true);
require $cfg;
$B = json_decode(file_get_contents($buildFile), true);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$esc = fn($s) => htmlspecialchars($s, ENT_COMPAT, 'UTF-8');
$kw = $db->real_escape_string($B['article']['keyword'][2]);
$r = $db->query("select query from oc_seo_url where keyword='$kw' and language_id=2")->fetch_row();
if (!$r || strpos($r[0], 'blogarticle_id=') !== 0) die("article keyword not found\n");
$aid = (int)substr($r[0], strlen('blogarticle_id='));
echo "DB: ", DB_DATABASE, " article $aid", $apply ? " APPLY\n" : " DRY RUN\n";
if ($apply) $db->begin_transaction();
foreach ($B['categories'] as $c) foreach ([2, 3] as $l) {
  $d = $esc($c['lang'][$l]['html']); $id = (int)$c['category_id'];
  if ($apply) { $st = $db->prepare("update oc_category_description set description=? where category_id=? and language_id=?"); $st->bind_param('sii', $d, $id, $l); $st->execute(); }
  echo "category $id/$l -> ", strlen($d), " bytes\n";
}
foreach ([2, 3] as $l) {
  $d = $esc($B['article']['lang'][$l]['html']);
  if ($apply) { $st = $db->prepare("update oc_oct_blogarticle_description set description=? where blogarticle_id=? and language_id=?"); $st->bind_param('sii', $d, $aid, $l); $st->execute(); }
  echo "article $aid/$l -> ", strlen($d), " bytes\n";
}
if ($apply) { $db->commit(); echo "COMMIT\n"; }
