<?php
/**
 * Masterclub (upc MC<code>) duplicate and link clean-up, driven by a JSON plan, one transaction, journal + rollback.
 * Decided by Vadym 2026-12-19 (list in save/masterclub/dups/).
 *
 * Plan keys (all optional, applied in this order):
 *   retire:  [{dup, dup_upc, keeper}]
 *            dup card: status 0, upc '1' . dup_upc, its SEO keywords -> 301 redirects (SEO URL Generator table)
 *            to the keeper's keyword of the same store/language; keeper gets the dup's categories and related links
 *            it lacks, and the dup's images when the keeper has fewer images than the dup.
 *   set_upc: [{product_id, from, to}]  exact TRIM(upc) check; after the run every 'to' must sit on exactly one card.
 *   text:    [{product_id, language_id, field, to | to_file, from | from_md5}]  field: name, meta_title, description.
 *            to_file: a file next to the plan holding the new value.
 *            'from' is compared as plain text, 'from_md5' against the raw column. name/meta_title are stored through
 *            oc_fit(); description is stored HTML-escaped (the form these rows already use).
 *   replace: [{product_id, language_id, field, search, replace, count}]  str_replace on the raw column,
 *            the number of occurrences must equal 'count'.
 *
 * Usage (lsphp74):
 *   php scripts/masterclub/mc_dups.php apply --config=html/config.php --plan=plan.json --journal=journal.json [--dry-run]
 *   php scripts/masterclub/mc_dups.php rollback --config=html/config.php --journal=journal.json [--dry-run]
 */
require __DIR__ . '/../lib/import_common.php';

$o = opts();
$cmd = $o['_cmd'];
$m = db_connect(need($o, 'config'));
$jfile = need($o, 'journal');
$dry = isset($o['dry-run']);
$TEXT_FIELDS = array('name', 'meta_title', 'description');

function one($m, $sql) { $r = rows($m, $sql); return $r ? $r[0] : null; }

q($m, 'START TRANSACTION');
try {
    if ($cmd === 'apply') {
        if (is_file($jfile)) throw new RuntimeException("journal $jfile exists");
        $plan = json_decode((string)file_get_contents(need($o, 'plan')), true);
        if (!is_array($plan)) throw new RuntimeException('bad plan');
        $J = array('db' => $m->db_name, 'applied' => date('c'), 'retire' => array(), 'set_upc' => array(), 'text' => array());

        foreach (isset($plan['retire']) ? $plan['retire'] : array() as $r) {
            $pid = (int)$r['dup'];
            $tid = (int)$r['keeper'];
            $d = one($m, "SELECT product_id, upc, status, image FROM oc_product WHERE product_id=$pid FOR UPDATE");
            if (!$d || trim($d['upc']) !== $r['dup_upc']) throw new RuntimeException("$pid: upc is not {$r['dup_upc']}");
            $t = one($m, "SELECT product_id, status, image FROM oc_product WHERE product_id=$tid FOR UPDATE");
            if (!$t || $t['status'] != 1) throw new RuntimeException("$pid: keeper $tid missing or disabled");
            // SEO keywords -> 301 to the keeper
            $seo = rows($m, "SELECT * FROM oc_seo_url WHERE query='product_id=$pid'");
            $tseo = array();
            foreach (rows($m, "SELECT store_id, language_id, keyword FROM oc_seo_url WHERE query='product_id=$tid'") as $s) $tseo[$s['store_id']][$s['language_id']] = $s['keyword'];
            $redir = array();
            foreach ($seo as $s) {
                if (!isset($tseo[$s['store_id']][$s['language_id']])) throw new RuntimeException("$pid: keeper $tid has no keyword for store {$s['store_id']} lang {$s['language_id']}");
                if (rows($m, "SELECT 1 FROM oc_seo_url_generator_redirects WHERE seo_url_old=" . e($m, $s['keyword']) . " AND store_id=" . (int)$s['store_id'] . " AND language_id=" . (int)$s['language_id'])) // one keyword may serve both languages
                    throw new RuntimeException("$pid: redirect for {$s['keyword']} already exists");
                q($m, "INSERT INTO oc_seo_url_generator_redirects SET store_id=" . (int)$s['store_id'] . ", language_id=" . (int)$s['language_id']
                    . ", seo_url_old=" . e($m, $s['keyword']) . ", seo_url_actual=" . e($m, $tseo[$s['store_id']][$s['language_id']]) . ", query='product_id=$tid'");
                $redir[] = (int)$m->insert_id;
            }
            q($m, "DELETE FROM oc_seo_url WHERE query='product_id=$pid'");
            q($m, "UPDATE oc_product SET status=0, upc=" . e($m, '1' . $r['dup_upc']) . ", date_modified=NOW() WHERE product_id=$pid");
            // categories the keeper lacks
            $cats = array();
            foreach (rows($m, "SELECT category_id FROM oc_product_to_category WHERE product_id=$pid AND category_id NOT IN (SELECT category_id FROM oc_product_to_category WHERE product_id=$tid)") as $c) {
                q($m, "INSERT INTO oc_product_to_category SET product_id=$tid, category_id=" . (int)$c['category_id']);
                $cats[] = (int)$c['category_id'];
            }
            // related links, both directions, without self links and existing ones
            $rel = array();
            foreach (rows($m, "SELECT product_id, related_id FROM oc_product_related WHERE product_id=$pid OR related_id=$pid") as $x) {
                $a = (int)$x['product_id'] == $pid ? $tid : (int)$x['product_id'];
                $b = (int)$x['related_id'] == $pid ? $tid : (int)$x['related_id'];
                if ($a == $b || rows($m, "SELECT 1 FROM oc_product_related WHERE product_id=$a AND related_id=$b")) continue;
                q($m, "INSERT INTO oc_product_related SET product_id=$a, related_id=$b");
                $rel[] = array($a, $b);
            }
            // images: only when the keeper has fewer than the dup
            $dimg = array_merge($d['image'] !== '' ? array($d['image']) : array(),
                array_column(rows($m, "SELECT image FROM oc_product_image WHERE product_id=$pid ORDER BY sort_order, product_image_id"), 'image'));
            $timg = array_merge($t['image'] !== '' ? array($t['image']) : array(),
                array_column(rows($m, "SELECT image FROM oc_product_image WHERE product_id=$tid"), 'image'));
            $added_img = array();
            if (count($timg) < count($dimg)) {
                $sort = (int)one($m, "SELECT IFNULL(MAX(sort_order),0) s FROM oc_product_image WHERE product_id=$tid")['s'];
                foreach ($dimg as $img) {
                    if (in_array($img, $timg, true)) continue;
                    q($m, "INSERT INTO oc_product_image SET product_id=$tid, image=" . e($m, $img) . ", sort_order=" . (++$sort));
                    $added_img[] = (int)$m->insert_id;
                    $timg[] = $img;
                }
            }
            q($m, "UPDATE oc_product SET date_modified=NOW() WHERE product_id=$tid");
            $J['retire'][] = array('dup' => $pid, 'keeper' => $tid, 'old_status' => (int)$d['status'], 'old_upc' => $d['upc'],
                'seo_rows' => $seo, 'redirect_ids' => $redir, 'added_categories' => $cats, 'added_related' => $rel, 'added_image_ids' => $added_img);
            say("retire $pid -> $tid: " . count($seo) . ' keywords -> 301, categories +' . count($cats) . ', related +' . count($rel) . ', images +' . count($added_img));
        }

        $targets = array();
        foreach (isset($plan['set_upc']) ? $plan['set_upc'] : array() as $u) {
            $pid = (int)$u['product_id'];
            $p = one($m, "SELECT upc FROM oc_product WHERE product_id=$pid FOR UPDATE");
            if (!$p || trim($p['upc']) !== $u['from']) throw new RuntimeException("$pid: upc is not [{$u['from']}] but [" . ($p ? $p['upc'] : 'no card') . ']');
            q($m, "UPDATE oc_product SET upc=" . e($m, $u['to']) . ", date_modified=NOW() WHERE product_id=$pid");
            $J['set_upc'][] = array('product_id' => $pid, 'old_upc' => $p['upc'], 'new_upc' => $u['to']);
            if ($u['to'][0] !== '1') $targets[$u['to']] = $pid;
            say("upc $pid: [{$p['upc']}] -> [{$u['to']}]");
        }
        foreach ($targets as $upc => $pid) {
            $n = rows($m, "SELECT product_id FROM oc_product WHERE TRIM(upc)=" . e($m, $upc));
            if (count($n) !== 1) throw new RuntimeException("$upc sits on " . count($n) . ' cards after the change: ' . implode(',', array_column($n, 'product_id')));
        }

        $touch = function ($pid, $lang, $field, $old, $new) use ($m, &$J) {
            q($m, "UPDATE oc_product_description SET `$field`=" . e($m, $new) . " WHERE product_id=$pid AND language_id=$lang");
            if ($m->affected_rows !== 1) throw new RuntimeException("$pid/$lang $field: update affected {$m->affected_rows} rows");
            q($m, "UPDATE oc_product SET date_modified=NOW() WHERE product_id=$pid");
            $J['text'][] = array('product_id' => $pid, 'language_id' => $lang, 'field' => $field, 'old' => $old, 'new' => $new);
        };
        foreach (isset($plan['text']) ? $plan['text'] : array() as $t) {
            $pid = (int)$t['product_id']; $lang = (int)$t['language_id']; $f = $t['field'];
            if (!in_array($f, $TEXT_FIELDS, true)) throw new RuntimeException("field $f not allowed");
            $cur = one($m, "SELECT `$f` v FROM oc_product_description WHERE product_id=$pid AND language_id=$lang FOR UPDATE");
            if (!$cur) throw new RuntimeException("$pid/$lang: no description row");
            if (isset($t['from_md5']) ? md5($cur['v']) !== $t['from_md5'] : !same_text($cur['v'], $t['from']))
                throw new RuntimeException("$pid/$lang $f: current value differs from the plan");
            if (isset($t['to_file'])) {   // long values (descriptions) live next to the plan
                $t['to'] = file_get_contents(dirname(need($o, 'plan')) . '/' . basename($t['to_file']));
                if ($t['to'] === false || trim($t['to']) === '') throw new RuntimeException("$pid/$lang: empty {$t['to_file']}");
            }
            $new = $f === 'description' ? htmlspecialchars(trim($t['to']), ENT_COMPAT, 'UTF-8') : oc_fit($t['to'], 255);
            $touch($pid, $lang, $f, $cur['v'], $new);
            say("text $pid/$lang $f set");
        }
        foreach (isset($plan['replace']) ? $plan['replace'] : array() as $t) {
            $pid = (int)$t['product_id']; $lang = (int)$t['language_id']; $f = $t['field'];
            if (!in_array($f, $TEXT_FIELDS, true)) throw new RuntimeException("field $f not allowed");
            $cur = one($m, "SELECT `$f` v FROM oc_product_description WHERE product_id=$pid AND language_id=$lang FOR UPDATE");
            $n = substr_count($cur['v'], $t['search']);
            if ($n !== (int)$t['count']) throw new RuntimeException("$pid/$lang $f: '{$t['search']}' found $n times, plan says {$t['count']}");
            $touch($pid, $lang, $f, $cur['v'], str_replace($t['search'], $t['replace'], $cur['v']));
            say("replace $pid/$lang $f: '{$t['search']}' -> '{$t['replace']}' x$n");
        }

        if ($dry) { q($m, 'ROLLBACK'); say('dry run, rolled back'); exit(0); }
        if (file_put_contents($jfile, json_encode($J, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE)) === false) throw new RuntimeException('cannot write journal');
        q($m, 'COMMIT');
        say("committed, journal $jfile");
    } elseif ($cmd === 'rollback') {
        $J = json_decode((string)file_get_contents($jfile), true);
        if (!$J || $J['db'] !== $m->db_name) throw new RuntimeException('journal missing or made for another DB');
        foreach (array_reverse($J['text']) as $t)
            q($m, "UPDATE oc_product_description SET `{$t['field']}`=" . e($m, $t['old']) . " WHERE product_id=" . (int)$t['product_id'] . " AND language_id=" . (int)$t['language_id']);
        foreach (array_reverse($J['set_upc']) as $u)
            q($m, "UPDATE oc_product SET upc=" . e($m, $u['old_upc']) . " WHERE product_id=" . (int)$u['product_id']);
        foreach (array_reverse($J['retire']) as $it) {
            $tid = (int)$it['keeper'];
            foreach ($it['added_image_ids'] as $id) q($m, "DELETE FROM oc_product_image WHERE product_image_id=" . (int)$id);
            foreach ($it['added_related'] as $ab) q($m, "DELETE FROM oc_product_related WHERE product_id=" . (int)$ab[0] . " AND related_id=" . (int)$ab[1]);
            foreach ($it['added_categories'] as $c) q($m, "DELETE FROM oc_product_to_category WHERE product_id=$tid AND category_id=" . (int)$c);
            foreach ($it['redirect_ids'] as $rid) q($m, "DELETE FROM oc_seo_url_generator_redirects WHERE seo_url_id=" . (int)$rid);
            foreach ($it['seo_rows'] as $s)
                q($m, "INSERT INTO oc_seo_url SET seo_url_id=" . (int)$s['seo_url_id'] . ", store_id=" . (int)$s['store_id'] . ", language_id=" . (int)$s['language_id']
                    . ", query=" . e($m, $s['query']) . ", keyword=" . e($m, $s['keyword']));
            q($m, "UPDATE oc_product SET status=" . (int)$it['old_status'] . ", upc=" . e($m, $it['old_upc']) . " WHERE product_id=" . (int)$it['dup']);
        }
        if ($dry) { q($m, 'ROLLBACK'); say('dry run, rolled back'); exit(0); }
        q($m, 'COMMIT');
        say('rolled back by journal');
    } else throw new RuntimeException('usage: apply|rollback');
} catch (Exception $ex) {
    q($m, 'ROLLBACK');
    fail($ex->getMessage());
}
