<?php
// Port the staging blog SEO keywords to another database (prod, 2026-12-17).
// 1) merge duplicates: disable the copy, move its UK keyword to the original (same as merge_dups.php);
// 2) insert missing keywords from a TSV: id <TAB> language_id <TAB> keyword.
// Usage: lsphp74 port_ukslugs.php <config.php> <keywords.tsv> <backup_dir> [--pairs=copy:original,...] [--apply]
// Before writing, every blog row of oc_seo_url and the status of the copies go to <backup_dir>/blog_seo_url_before_<ts>.json.
require __DIR__ . '/lib.php';
[$cfg, $tsv, $bdir] = [$argv[1], $argv[2], $argv[3]];
$apply = in_array('--apply', $argv, true);
$pairs = [];
foreach ($argv as $a) if (strpos($a, '--pairs=') === 0) foreach (explode(',', substr($a, 8)) as $p) { [$c, $o] = array_map('intval', explode(':', $p)); $pairs[$c] = $o; }
$db = blog_db($cfg);
echo "database: " . DB_DATABASE . "\n";
$rows = [];
foreach (file($tsv, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $l) {
  [$id, $lang, $kw] = explode("\t", $l);
  if (!preg_match('~^[a-z0-9-]+$~', $kw) || !in_array((int)$lang, [2, 3], true)) { fwrite(STDERR, "bad row: $l\n"); exit(1); }
  $rows[] = [(int)$id, (int)$lang, $kw];
}
$db->begin_transaction();
try {
  $backup = ['seo_url' => $db->query("select * from oc_seo_url where query like 'blogarticle_id=%'")->fetch_all(MYSQLI_ASSOC), 'copies' => []];
  foreach ($pairs as $copy => $orig) {
    $backup['copies'][$copy] = $db->query("select blogarticle_id, status from oc_oct_blogarticle where blogarticle_id=$copy")->fetch_assoc();
    $db->query("update oc_oct_blogarticle set status=0 where blogarticle_id=$copy and status=1");
    if ($db->affected_rows !== 1) throw new RuntimeException("disable $copy");
    echo "disabled $copy (original $orig)\n";
    if (!$db->query("select 1 from oc_seo_url where query='blogarticle_id=$orig' and language_id=3")->num_rows) {
      $db->query("update oc_seo_url set query='blogarticle_id=$orig' where query='blogarticle_id=$copy' and language_id=3");
      if ($db->affected_rows !== 1) throw new RuntimeException("move uk keyword $copy -> $orig");
      echo "  uk keyword of $copy moved to $orig\n";
    }
  }
  $ins = $db->prepare("insert into oc_seo_url (store_id, language_id, query, keyword) values (0, ?, ?, ?)");
  $n = 0; $ids = [];
  foreach ($rows as [$id, $lang, $kw]) {
    $q = "blogarticle_id=$id";
    if (!$db->query("select 1 from oc_oct_blogarticle where blogarticle_id=$id and status=1")->num_rows) throw new RuntimeException("article $id missing or disabled");
    if ($db->query("select 1 from oc_seo_url where query='$q' and language_id=$lang")->num_rows) { echo "skip $id/$lang: already has a keyword\n"; continue; }
    $t = $db->query("select query, language_id from oc_seo_url where keyword='" . $db->real_escape_string($kw) . "'")->fetch_row();
    if ($t) throw new RuntimeException("keyword $kw taken by {$t[0]} lang {$t[1]}");
    $ins->bind_param('iss', $lang, $q, $kw); $ins->execute();
    if ($ins->affected_rows !== 1) throw new RuntimeException("insert $id/$lang");
    $ids[] = $db->insert_id; $n++;
  }
  echo "inserted $n keywords" . ($ids ? " (seo_url_id " . min($ids) . "-" . max($ids) . ")" : "") . "\n";
  if (!$apply) { $db->rollback(); echo "DRY RUN (rolled back)\n"; exit(0); }
  $bfile = rtrim($bdir, '/') . '/blog_seo_url_before_' . date('Ymd_His') . '.json';
  $backup['inserted_seo_url_ids'] = $ids;
  if (file_put_contents($bfile, json_encode($backup, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT)) === false) throw new RuntimeException('backup failed');
  echo "backup: $bfile\n";
  $db->commit(); echo "COMMIT\n";
} catch (Throwable $e) { $db->rollback(); fwrite(STDERR, "ROLLBACK: " . $e->getMessage() . "\n"); exit(1); }
