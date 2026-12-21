<?php
/** dups_refs.php --config=<config.php> --plan=<mc_dups plan> --journal=<file> [--dry-run]: reviews and blog product blocks of retired duplicates go to the kept cards. lsphp74 */
require_once __DIR__ . '/../lib/import_common.php'; array_splice($argv, 1, 0, 'move'); $o = opts(); $m = db_connect(need($o, 'config')); $jf = need($o, 'journal'); if (is_file($jf)) fail('journal exists');
$J = array('db' => $m->db_name, 'review' => array(), 'blog' => array()); q($m, 'START TRANSACTION');
try { foreach (json_decode(file_get_contents(need($o, 'plan')), true)['retire'] as $r) { $d = (int)$r['dup']; $k = (int)$r['keeper'];
        foreach (rows($m, "SELECT review_id FROM oc_review WHERE product_id=$d") as $x) { q($m, "UPDATE oc_review SET product_id=$k WHERE review_id=" . (int)$x['review_id']); $J['review'][] = array($x['review_id'], $d, $k); }
        foreach (rows($m, "SELECT blogarticle_id b FROM oc_oct_blogarticle_related WHERE related_id=$d") as $x) { $b = (int)$x['b']; $has = rows($m, "SELECT 1 FROM oc_oct_blogarticle_related WHERE blogarticle_id=$b AND related_id=$k");
            q($m, $has ? "DELETE FROM oc_oct_blogarticle_related WHERE blogarticle_id=$b AND related_id=$d" : "UPDATE oc_oct_blogarticle_related SET related_id=$k WHERE blogarticle_id=$b AND related_id=$d"); $J['blog'][] = array($b, $d, $k, count($has)); } }
    if (isset($o['dry-run'])) q($m, 'ROLLBACK'); else { file_put_contents($jf, json_encode($J)) || fail('no journal'); q($m, 'COMMIT'); } say($m->db_name . ' ' . json_encode($J)); } catch (Exception $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
