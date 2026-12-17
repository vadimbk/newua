<?php
// Change the name (H1) of one blog article for one language (oc_oct_blogarticle_description.name).
// Only for H1 changes approved by the owner. Keyword, meta_keyword and the other columns are not touched.
// Usage: lsphp74 set_name.php <config.php> <article_id> <language_id> <new name> <backup_dir> [--apply]
// The name must be non-empty plain text without &<>"' characters (stored as is).
// Before writing, the current row's name is saved to <backup_dir>/blog_<id>_<lang>_name_before_<timestamp>.json.
require __DIR__ . '/lib.php';
[$cfg, $id, $lang, $name, $bdir] = [$argv[1], (int)$argv[2], (int)$argv[3], $argv[4], $argv[5]];
$apply = in_array('--apply', $argv, true);
if (!$id || !$lang || $name === '' || preg_match('~[&<>"\']~', $name)) { fwrite(STDERR, "bad arguments\n"); exit(1); }
$db = blog_db($cfg);
$cur = $db->query("select blogarticle_id, language_id, name from oc_oct_blogarticle_description where blogarticle_id=$id and language_id=$lang")->fetch_assoc();
if (!$cur) { fwrite(STDERR, "no row for article $id language $lang\n"); exit(1); }
$old = blog_render($cur['name']);
printf("article %d lang %d name: %s -> %s\n", $id, $lang, $old, $name);
if ($old === $name) { echo "same\n"; exit(0); }
if (!$apply) { echo "dry-run\n"; exit(0); }
$bfile = rtrim($bdir, '/') . "/blog_{$id}_{$lang}_name_before_" . date('Ymd_His') . '.json';
if (file_put_contents($bfile, json_encode($cur, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bfile\n";
$upd = $db->prepare("update oc_oct_blogarticle_description set name=? where blogarticle_id=? and language_id=?");
$upd->bind_param('sii', $name, $id, $lang);
$upd->execute();
if ($upd->affected_rows !== 1) { fwrite(STDERR, "update failed\n"); exit(1); }
echo "written\n";
