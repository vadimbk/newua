<?php
/**
 * Write the HOEGERT card plan of build.py / content.py (texts RU+UK, the whole attribute set, main photo and gallery). lsphp74.
 * Made from yato_enrich/toya_enrich.php; differences: the attribute set and the gallery of a card are replaced as a whole.
 *   plan     --config=<config.php> --save=<dir> [--no-lang-complete]  - <dir>/content.json -> plan_<db>.json, prints a summary; a card with
 *            one language row first gets the other one (lang_complete.py: size sibling, else AI Studio translation of the name), the only write
 *   apply    --config=<config.php> --save=<dir>             - one transaction, stops when a card changed since the plan; journal before_<db>_<time>.json
 *   rollback --config=<config.php> --journal=<before.json>  - texts, attributes, main photo and gallery back as they were
 * content.json: pid -> {desc: {2, 3}, attrs: [[RU name, UK name, ru, uk]], main: path below image/ ('' = keep), gallery: [paths] (null = keep)}.
 * Attributes go by the RU+UK name pair (ls and prod may differ in ids); a pair that does not exist is created in group 8.
 * Names, meta, prices, stock, codes, URLs and categories are never touched. A card with one language row is a defect (ru_row_add.php auto).
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
function index_all($m) {
    $i = array();
    foreach (rows($m, "SELECT r.attribute_id id, r.name ru, u.name uk, COALESCE(c.n,0) used FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3
                       LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=r.attribute_id WHERE r.language_id=2 ORDER BY used DESC, id") as $r) { $k = attr_pair_key(oc_plain($r['ru']), oc_plain($r['uk'])); if (!isset($i[$k])) $i[$k] = (int)$r['id']; }
    return $i;
}
function card_state($m, $pid) {
    $s = array('image' => rows($m, "SELECT image FROM oc_product WHERE product_id=$pid")[0]['image'], 'desc' => array());
    foreach (rows($m, "SELECT language_id, description FROM oc_product_description WHERE product_id=$pid ORDER BY language_id") as $r) $s['desc'][$r['language_id']] = $r['description'];
    $s['attrs'] = rows($m, "SELECT attribute_id, language_id, text FROM oc_product_attribute WHERE product_id=$pid ORDER BY attribute_id, language_id");
    $s['images'] = rows($m, "SELECT product_image_id, image, sort_order FROM oc_product_image WHERE product_id=$pid ORDER BY product_image_id");
    return $s;
}
$o = opts(); $cmd = isset($argv[1]) ? $argv[1] : ''; $m = db_connect(need($o, 'config'), $cmd === 'plan'); $img = dirname(need($o, 'config')) . '/image/';
if ($cmd === 'rollback') {
    $J = json_decode(file_get_contents(need($o, 'journal')), true); if (!$J) fail('bad journal');
    q($m, 'START TRANSACTION');
    foreach ($J as $pid => $s) { $pid = (int)$pid;
        q($m, "UPDATE oc_product SET image=" . e($m, $s['image']) . " WHERE product_id=$pid");
        foreach ($s['desc'] as $l => $d) q($m, "UPDATE oc_product_description SET description=" . e($m, $d) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid"); q($m, "DELETE FROM oc_product_image WHERE product_id=$pid");
        foreach ($s['attrs'] as $a) q($m, "INSERT INTO oc_product_attribute SET product_id=$pid, attribute_id=" . (int)$a['attribute_id'] . ", language_id=" . (int)$a['language_id'] . ", text=" . e($m, $a['text']));
        foreach ($s['images'] as $a) q($m, "INSERT INTO oc_product_image SET product_image_id=" . (int)$a['product_image_id'] . ", product_id=$pid, image=" . e($m, $a['image']) . ", sort_order=" . (int)$a['sort_order']);
    }
    q($m, 'COMMIT'); say(count($J) . ' cards rolled back'); exit;
}
$dir = need($o, 'save');
if ($cmd === 'plan') {
    $IN = json_decode(file_get_contents("$dir/content.json"), true); if (!$IN) fail('no content.json');
    $one = rows($m, 'SELECT product_id FROM oc_product_description WHERE language_id IN (2,3) AND product_id IN (' . implode(',', array_map('intval', array_keys($IN))) . ') GROUP BY product_id HAVING COUNT(*) < 2');
    if ($one && !isset($o['no-lang-complete'])) {   // the missing language is made at once (Vadym 2026-12-22), not reported for later
        say(count($one) . ' cards with one language row: lang_complete.py');
        passthru('python3 ' . escapeshellarg(__DIR__ . '/lang_complete.py') . ' --config=' . escapeshellarg(need($o, 'config')) . ' --dir=' . escapeshellarg("$dir/lang"), $rc);
        if ($rc) say("lang_complete.py exit $rc: the cards still without a row are defects below");
    }
    $ix = index_all($m); $P = array(); $new = array(); $bad = array(); $n = array('cards' => 0, 'texts' => 0, 'attrs add' => 0, 'attrs change' => 0, 'attrs same' => 0, 'attrs del' => 0, 'main' => 0, 'gallery' => 0);
    foreach ($IN as $pid => $c) { $pid = (int)$pid; $s = card_state($m, $pid); if (count($s['desc']) < 2) { $bad[] = "$pid\t-\tno description row in one language: lang_complete.py did not make it (see its output)\t\t"; continue; }
        $cur = array(); foreach ($s['attrs'] as $r) $cur[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']);
        $p = array('before' => $s, 'desc' => array(), 'attrs' => array(), 'del' => array(), 'main' => '', 'gallery' => null); $used = array(); $keep = array();
        foreach ($c['attrs'] as $a) { $k = attr_pair_key($a[0], $a[1]); $id = attr_mains_id($m, $pid, $a[0], $a[2], isset($ix[$k]) ? $ix[$k] : 0); if (!$id) $new[$k] = array($a[0], $a[1]);
            if (isset($used[$k])) fail("$pid: $a[0] twice"); $used[$k] = 1; if (trim($a[2]) === '' || trim($a[3]) === '') fail("$pid: $a[0] empty");
            if ($d = attr_row_defect(array('name_ru' => $a[0], 'name_uk' => $a[1], 'text_ru' => $a[2], 'text_uk' => $a[3]))) { $bad[] = "$pid\t$a[0]\t$d\t$a[2]\t$a[3]"; continue; }
            if ($id) $keep[$id] = 1;
            if ($id && isset($cur[$id][2], $cur[$id][3]) && $cur[$id][2] === $a[2] && $cur[$id][3] === $a[3]) { $n['attrs same']++; continue; }
            $n[$id && isset($cur[$id]) ? 'attrs change' : 'attrs add']++; $p['attrs'][] = array('aid' => $id, 'key' => $k, 'name' => $a[0], 'ru' => $a[2], 'uk' => $a[3]); }
        foreach ($cur as $id => $t) if (!isset($keep[$id])) { $p['del'][] = $id; $n['attrs del']++; }
        foreach (array(2, 3) as $l) if (isset($c['desc'][$l]) && oc_plain($s['desc'][$l]) !== $c['desc'][$l]) $p['desc'][$l] = $c['desc'][$l];
        if ($c['main'] !== '' && $c['main'] !== $s['image']) $p['main'] = $c['main'];
        if (isset($c['gallery']) && is_array($c['gallery']) && $c['gallery'] !== array_map(function ($r) { return oc_plain($r['image']); }, $s['images'])) $p['gallery'] = $c['gallery'];
        foreach (array_filter(array_merge(array($p['main']), (array)$p['gallery'])) as $x) if (!is_file($img . $x)) fail("$pid: no file $x");
        $n['texts'] += count($p['desc']); $n['main'] += $p['main'] !== ''; $n['gallery'] += $p['gallery'] !== null;
        if ($p['desc'] || $p['attrs'] || $p['del'] || $p['main'] || $p['gallery'] !== null) { $P[$pid] = $p; $n['cards']++; }
    }
    if ($bad) { file_put_contents("$dir/defects_{$m->db_name}.tsv", implode("\n", $bad) . "\n"); fail(count($bad) . " rows with defects, nothing planned: $dir/defects_{$m->db_name}.tsv"); }
    file_put_contents("$dir/plan_{$m->db_name}.json", json_encode(array('db' => $m->db_name, 'new' => $new, 'cards' => $P), JSON_UNESCAPED_UNICODE));
    say($m->db_name . ' ' . json_encode($n) . ', new attributes ' . count($new)); foreach ($new as $a) say("  $a[0] / $a[1]"); exit;
}
if ($cmd !== 'apply') fail('plan | apply | rollback');
$PL = json_decode(file_get_contents("$dir/plan_{$m->db_name}.json"), true); if (!$PL || $PL['db'] !== $m->db_name) fail('no plan for this DB');
// visitors raise oc_product.viewed all the time: under REPEATABLE READ with snapshot checks (MariaDB 11.8) that aborts the transaction
q($m, 'SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED');
q($m, 'START TRANSACTION');
try {
    $before = array(); foreach ($PL['cards'] as $pid => $c) { $s = card_state($m, (int)$pid); if ($s != $c['before']) throw new RuntimeException("card $pid changed after the plan"); $before[$pid] = $s; }
    $jf = "$dir/before_{$m->db_name}_" . date('Ymd_His') . '.json'; if (!file_put_contents($jf, json_encode($before, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    $new = array(); foreach ($PL['new'] as $k => $a) $new[$k] = attr_create($m, $a[0], $a[1]); $n = 0;
    foreach ($PL['cards'] as $pid => $c) { $pid = (int)$pid;
        foreach ($c['desc'] as $l => $h) q($m, "UPDATE oc_product_description SET description=" . e($m, oc($h)) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        foreach ($c['del'] as $a) q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=" . (int)$a);
        foreach ($c['attrs'] as $a) { $aid = $a['aid'] ?: $new[$a['key']]; q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid"); attr_write_row($m, $pid, $aid, $a['ru'], $a['uk']); $n++; }
        if ($c['main'] !== '') q($m, "UPDATE oc_product SET image=" . e($m, $c['main']) . " WHERE product_id=$pid");
        if ($c['gallery'] !== null) { q($m, "DELETE FROM oc_product_image WHERE product_id=$pid"); foreach ($c['gallery'] as $i => $x) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, $x) . ", sort_order=" . ($i + 1)); }
    }
    foreach ($PL['cards'] as $pid => $c) { $s = card_state($m, (int)$pid); $have = array(); foreach ($s['attrs'] as $r) $have[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']); // read everything back
        foreach ($c['desc'] as $l => $h) if (oc_plain($s['desc'][$l]) !== $h) throw new RuntimeException("$pid: text $l differs after the write");
        foreach ($c['attrs'] as $a) { $aid = $a['aid'] ?: $new[$a['key']]; if (!isset($have[$aid][2], $have[$aid][3]) || $have[$aid][2] !== $a['ru'] || $have[$aid][3] !== $a['uk']) throw new RuntimeException("$pid: $a[name] differs after the write"); }
        foreach ($c['del'] as $a) if (isset($have[$a])) throw new RuntimeException("$pid: attribute $a not deleted");
        if ($c['gallery'] !== null && count($s['images']) !== count($c['gallery'])) throw new RuntimeException("$pid: photo rows"); }
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say($m->db_name . ': ' . count($PL['cards']) . " cards, $n attribute rows, " . count($new) . " new attributes, journal $jf");
