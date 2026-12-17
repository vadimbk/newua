<?php
// Rename the SEO keyword of one blog article in one language and repoint links to it in all blog texts.
// Usage: lsphp74 rename_blog_keyword.php <config.php> <article_id> <language_id> <old_keyword> <new_keyword> <backup_dir> [--apply]
// Checks: the current keyword equals <old_keyword>, <new_keyword> is free in oc_seo_url and matches [a-z0-9-].
// Links: href="[scheme://host]<prefix><old_keyword>" followed by ", ? or # becomes <prefix><new_keyword>
// (prefix /uk/ for language 3, / for language 2). Host part, query and fragment are kept.
// Before writing, the oc_seo_url row and the affected description rows go to
// <backup_dir>/blog_<id>_keyword_<lang>_before_<timestamp>.json. Everything is written in one transaction.
require __DIR__ . '/lib.php';
[$cfg, $id, $lang, $old, $new, $bdir] = [$argv[1], (int)$argv[2], (int)$argv[3], $argv[4], $argv[5], $argv[6]];
$apply = in_array('--apply', $argv, true);
$prefix = [2 => '/', 3 => '/uk/'][$lang] ?? null;
if (!$id || $prefix === null || !preg_match('~^[a-z0-9-]+$~', $old) || !preg_match('~^[a-z0-9-]+$~', $new) || $old === $new) {
  fwrite(STDERR, "bad arguments\n"); exit(1);
}
$db = blog_db($cfg);
echo "database: " . DB_DATABASE . "\n";
$rows = $db->query("select * from oc_seo_url where store_id=0 and language_id=$lang and query='blogarticle_id=$id'")->fetch_all(MYSQLI_ASSOC);
if (count($rows) !== 1) { fwrite(STDERR, "expected 1 seo_url row, found " . count($rows) . "\n"); exit(1); }
$seo = $rows[0];
if ($seo['keyword'] !== $old) { fwrite(STDERR, "current keyword is '{$seo['keyword']}', not '$old'\n"); exit(1); }
$e = $db->real_escape_string($new);
if ($db->query("select 1 from oc_seo_url where keyword='$e'")->num_rows) { fwrite(STDERR, "keyword '$new' is already used\n"); exit(1); }
echo "seo_url {$seo['seo_url_id']}: $old -> $new\n";

$re = '~(href="(?:https?://[^/"]*)?)' . preg_quote($prefix . $old, '~') . '(?=["?#])~';
$to = '${1}' . $prefix . $new;
$like = $db->real_escape_string($old);
$r = $db->query("select blogarticle_id, language_id, description from oc_oct_blogarticle_description where description like '%$like%' order by 1,2");
$backup = ['seo_url' => $seo, 'descriptions' => []];
$changes = [];
while ($x = $r->fetch_assoc()) {
  $html = blog_render($x['description']);
  $n = 0;
  $out = preg_replace($re, $to, $html, -1, $n);
  echo "description {$x['blogarticle_id']}/{$x['language_id']}: $n link(s)\n";
  if (!$n) continue;
  $backup['descriptions'][] = $x;
  $changes[] = [(int)$x['blogarticle_id'], (int)$x['language_id'], blog_store($out)];
}
if (!$apply) { echo "dry-run\n"; exit(0); }

$bfile = rtrim($bdir, '/') . "/blog_{$id}_keyword_{$lang}_before_" . date('Ymd_His') . '.json';
if (file_put_contents($bfile, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bfile\n";
$db->begin_transaction();
try {
  $u = $db->prepare("update oc_seo_url set keyword=? where seo_url_id=? and keyword=?");
  $sid = (int)$seo['seo_url_id'];
  $u->bind_param('sis', $new, $sid, $old); $u->execute();
  if ($u->affected_rows !== 1) throw new RuntimeException('seo_url update failed');
  $d = $db->prepare("update oc_oct_blogarticle_description set description=? where blogarticle_id=? and language_id=?");
  foreach ($changes as [$aid, $l, $s]) {
    $d->bind_param('sii', $s, $aid, $l); $d->execute();
    if ($d->affected_rows !== 1) throw new RuntimeException("description update failed $aid/$l");
  }
  $db->commit();
} catch (Throwable $ex) { $db->rollback(); fwrite(STDERR, "ROLLBACK: " . $ex->getMessage() . "\n"); exit(1); }
echo "written\n";
