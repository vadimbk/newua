<?php
// Merge exact-copy blog duplicates: disable the copy, move the copy's UK keyword to the original when the original has none.
// Redirects of the copies' URLs live in html/.htaccess (RedirectMatch 301).
// Usage: lsphp74 merge_dups.php <config.php> [--pairs=copy:original,...] [--apply]
require __DIR__ . '/lib.php';
$db = blog_db($argv[1]); $apply = in_array('--apply', $argv, true);
$pairs = [324 => 173, 325 => 178, 330 => 323, 326 => 299, 321 => 266];   // copy => original (first run)
foreach ($argv as $a) if (strpos($a, '--pairs=') === 0) { $pairs = []; foreach (explode(',', substr($a, 8)) as $p) { [$c, $o] = array_map('intval', explode(':', $p)); $pairs[$c] = $o; } }
$db->begin_transaction();
try {
  foreach ($pairs as $copy => $orig) {
    $db->query("update oc_oct_blogarticle set status=0 where blogarticle_id=$copy and status=1");
    if ($db->affected_rows !== 1) throw new RuntimeException("disable $copy");
    echo "disabled $copy (original $orig)\n";
    $hasUk = $db->query("select keyword from oc_seo_url where query='blogarticle_id=$orig' and language_id=3")->fetch_row();
    if (!$hasUk) {
      $db->query("update oc_seo_url set query='blogarticle_id=$orig' where query='blogarticle_id=$copy' and language_id=3");
      if ($db->affected_rows !== 1) throw new RuntimeException("move uk keyword $copy -> $orig");
      echo "  uk keyword of $copy moved to $orig\n";
    }
  }
  if ($apply) { $db->commit(); echo "COMMIT\n"; } else { $db->rollback(); echo "DRY RUN (rolled back)\n"; }
} catch (Throwable $e) { $db->rollback(); echo "ROLLBACK: ", $e->getMessage(), "\n"; exit(1); }
