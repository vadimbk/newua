<?php
/**
 * lost_check.php <config.php> <work dir> <out dir>: every old attribute row of the cards (dump_ls_0.json) is still on the card, or was removed
 * on purpose (cards.json del of build.py: covered by a supplier row or a name rule). Lists the rest and any card with fewer rows than the plan expects.
 */
require_once __DIR__ . '/../lib/attr_common.php';
$cfg = $argv[1]; $W = $argv[2]; $O = $argv[3];
$m = db_connect($cfg, true);
$D = json_decode(file_get_contents("$W/dump_ls_0.json"), true); $C = json_decode(file_get_contents("$O/cards.json"), true);
$bad = 0;
foreach ($C as $pid => $c) { $pid = (int)$pid; $now = array();
    foreach (rows($m, "SELECT attribute_id, language_id FROM oc_product_attribute WHERE product_id=$pid") as $r) $now[(int)$r['attribute_id']] = 1;
    $del = array_flip(array_map('intval', $c['del']));
    foreach ($D[$pid]['attrs'] as $a) { $id = (int)$a[0]; if (!isset($now[$id]) && !isset($del[$id])) { $bad++; say("$pid lost: $a[2] = $a[3]"); } }
    say("$pid rows now " . count($now) . ", attributes planned " . count($c['attrs']) . ", old kept " . count($c['keep_old']));
}
say("lost rows: $bad");
