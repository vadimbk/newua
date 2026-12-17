<?php
// Write one reviewed blog article: description, shot_description, meta_title, meta_description per language.
// Input JSON: {"id": 267, "langs": {"2": {"description_file": "...", "shot_description": "...", "meta_title": "...",
// "meta_description": "..."}, "3": {...}}}. Name (H1), keyword and meta_keyword are not touched.
// Before writing, the current rows are saved to <backup_dir>/blog_<id>_before_<timestamp>.json.
// Usage: lsphp74 deploy_article.php <config.php> <input.json> <backup_dir> [--apply]
require __DIR__ . '/lib.php';
[$cfg, $in, $bdir] = [$argv[1], $argv[2], $argv[3]];
$apply = in_array('--apply', $argv, true);
$d = json_decode(file_get_contents($in), true);
$id = (int)$d['id'];
$db = blog_db($cfg);
$cur = [];
$r = $db->query("select * from oc_oct_blogarticle_description where blogarticle_id=$id order by language_id");
while ($x = $r->fetch_assoc()) $cur[$x['language_id']] = $x;
if (count($cur) !== count($d['langs'])) { fwrite(STDERR, "language rows mismatch\n"); exit(1); }
$plain = function ($s, $what) {
  if ($s === '' || preg_match('~[&<>"\']~', $s)) { fwrite(STDERR, "$what: empty or has characters that need escaping\n"); exit(1); }
  return $s;
};
$new = [];
foreach ($d['langs'] as $l => $f) {
  if (!isset($cur[$l])) { fwrite(STDERR, "no row for language $l\n"); exit(1); }
  $html = file_get_contents($f['description_file']);
  $new[$l] = [
    'description' => blog_store(rtrim($html, "\n")),
    'shot_description' => $plain($f['shot_description'], "shot $l"),
    'meta_title' => $plain($f['meta_title'], "meta_title $l"),
    'meta_description' => $plain($f['meta_description'], "meta_description $l"),
  ];
  foreach ($new[$l] as $k => $v) {
    $old = blog_render($cur[$l][$k]); $nv = blog_render($v);
    printf("lang %d %-17s %s (%d -> %d chars)\n", $l, $k, $old === $nv ? 'same' : 'CHANGE', mb_strlen($old), mb_strlen($nv));
  }
}
if (!$apply) { echo "dry-run\n"; exit(0); }
$bfile = rtrim($bdir, '/') . "/blog_{$id}_before_" . date('Ymd_His') . '.json';
if (file_put_contents($bfile, json_encode(array_values($cur), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bfile\n";
$upd = $db->prepare("update oc_oct_blogarticle_description set description=?, shot_description=?, meta_title=?, meta_description=? where blogarticle_id=? and language_id=?");
$db->begin_transaction();
try {
  foreach ($new as $l => $v) {
    $upd->bind_param('ssssii', $v['description'], $v['shot_description'], $v['meta_title'], $v['meta_description'], $id, $l);
    $upd->execute();
    if ($upd->affected_rows !== 1) throw new RuntimeException("update failed for language $l");
  }
  $db->commit();
} catch (Throwable $e) { $db->rollback(); fwrite(STDERR, "ROLLBACK: " . $e->getMessage() . "\n"); exit(1); }
echo "written\n";
