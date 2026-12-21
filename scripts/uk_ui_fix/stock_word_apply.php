<?php
/* stock_word_apply.php <config.php> <plan.json> <backup.json> : writes the plan, every field must still hold the old text. Prints category ids for the cache purge. */
require $argv[1]; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$d = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $d->set_charset('utf8'); $p = DB_PREFIX;
$plan = json_decode(file_get_contents($argv[2]), true); if (is_file($argv[3])) die("backup exists\n"); file_put_contents($argv[3], json_encode($plan, JSON_UNESCAPED_UNICODE));
$len = array(); $d->begin_transaction(); $n = 0;
foreach ($plan as $x) { list($t, $pk, $id, $l, $c, $old, $new) = $x; $w = "`$pk`=" . (int)$id . ' AND language_id=' . (int)$l;
  if (!isset($len["$t.$c"])) $len["$t.$c"] = (int)$d->query("SELECT CHARACTER_MAXIMUM_LENGTH m FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='$p$t' AND column_name='$c'")->fetch_row()[0];
  $r = $d->query("SELECT `$c` v FROM `$p$t` WHERE $w"); if ($r->num_rows != 1 || $r->fetch_assoc()['v'] !== $old || mb_strlen($new) > $len["$t.$c"]) { $d->rollback(); unlink($argv[3]); die("MISMATCH $t $id/$l $c, nothing written\n"); }
  $d->query("UPDATE `$p$t` SET `$c`='" . $d->real_escape_string($new) . "' WHERE $w"); $n += $d->affected_rows; }
if ($n != count($plan)) { $d->rollback(); unlink($argv[3]); die("written $n of " . count($plan) . "\n"); } $d->commit();
$ids = array(); foreach ($plan as $x) { if ($x[0] == 'category_description') $ids[$x[2]] = 1; elseif ($x[0] == 'ocfilter_page_description') { $r = $d->query("SELECT category_id FROM {$p}ocfilter_page WHERE ocfilter_page_id=" . (int)$x[2])->fetch_row(); if ($r) $ids[$r[0]] = 1; } else { $r = $d->query("SELECT category_id FROM {$p}seo_faq WHERE faq_id=" . (int)$x[2])->fetch_row(); if ($r) $ids[$r[0]] = 1; } }
echo DB_DATABASE, " written $n fields\n"; file_put_contents($argv[2] . '.cats', implode("\n", array_keys($ids)));
