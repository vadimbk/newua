<?php
/**
 * Write the enriched STANLEY cards (2067, manufacturer 300: texts RU+UK, attributes, photos) of stanley.ua and the other STANLEY sites, Rozetka and kvshop data (read 2026-12-22). lsphp74.
 * Copy of bosch_enrich/bosch_enrich.php.
 *   plan     --config=<config.php> --save=<dir>             - read only: content.json -> plan_<db>.json, prints a summary
 *   apply    --config=<config.php> --save=<dir>             - one transaction, stops when a card changed since the plan; journal before_<db>_<time>.json
 *   rollback --config=<config.php> --journal=<before.json>  - put texts, attributes and photos back
 * content.json (content.py): pid -> {desc: {2, 3}, attrs: [[RU name, UK name, ru, uk(, 'ext')]], del: [[RU name, UK name]], main, extra: [path below image/]}.
 * Attributes go by the RU+UK name pair, so ls and prod may differ in ids. Names, meta, prices, URLs and categories are never touched.
 */
if (!defined('STDERR')) define('STDERR', fopen('php://stderr', 'w'));
require_once __DIR__ . '/../lib/attr_common.php';
/** attributes by name pair, the most used first: [every group but "Дополнительные характеристики", that group alone, the first of those groups
 *  by the RU name alone (the UK name of the shop is spelled otherwise: "П'єзозапал" / "П'єзозапалювання", 2026-12-22)]; an attribute of
 *  group 0 or of a group without a name is not shown on the card, so it is never used */
function index_all($m, $ext) {
    $i = array(); $x = array(); $r1 = array();
    foreach (rows($m, "SELECT r.attribute_id id, r.name ru, u.name uk, a.attribute_group_id g, COALESCE(c.n,0) used FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 JOIN oc_attribute a ON a.attribute_id=r.attribute_id
                       JOIN oc_attribute_group_description g ON g.attribute_group_id=a.attribute_group_id AND g.language_id=2 AND g.name<>'' LEFT JOIN (SELECT attribute_id, COUNT(*) n FROM oc_product_attribute GROUP BY attribute_id) c ON c.attribute_id=r.attribute_id WHERE r.language_id=2 ORDER BY used DESC, id") as $r) {
        $k = attr_pair_key($r['ru'], $r['uk']); if ($ext && (int)$r['g'] === $ext) { if (!isset($x[$k])) $x[$k] = (int)$r['id']; } else { if (!isset($i[$k])) $i[$k] = (int)$r['id']; if (!isset($r1[attr_key($r['ru'])])) $r1[attr_key($r['ru'])] = (int)$r['id']; } }
    return array($i, $x, $r1);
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
    list($ix, $ixe, $ixr) = index_all($m, attr_group_ext($m, false)); $P = array(); $new = array(); $n = array('cards' => 0, 'texts' => 0, 'attrs add' => 0, 'attrs change' => 0, 'attrs same' => 0, 'del' => 0, 'main' => 0, 'extra' => 0);
    foreach ($IN as $pid => $c) { $pid = (int)$pid; $s = card_state($m, $pid); if (count($s['desc']) < 2) fail("$pid: no text rows");
        $cur = array(); foreach ($s['attrs'] as $r) $cur[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']);
        $p = array('before' => $s, 'desc' => array(), 'attrs' => array(), 'del' => array(), 'main' => '', 'extra' => array()); $used = array();
        foreach ($c['attrs'] as $a) { $k = attr_pair_key($a[0], $a[1]); $ext = isset($a[4]) && $a[4] === 'ext'; // ext: a rare parameter, its own row in the group "Дополнительные характеристики" unless the shop has the name already
            if (isset($used[$k])) fail("$pid: $a[0] twice");
            $rk = attr_key($a[0]); $any = isset($ix[$k]) ? $ix[$k] : (isset($ixe[$k]) ? $ixe[$k] : (isset($ixr[$rk]) ? $ixr[$rk] : 0));   // never a second attribute of one name
            if ($ext) { $id = $any; if (!$id) { $k = 'x|' . $k; $new[$k] = array($a[0], $a[1], 'ext'); } }
            else { $id = attr_mains_id($m, $pid, $a[0], $a[2], $any); if (!$id) $new[$k] = array($a[0], $a[1]); }
            $used[attr_pair_key($a[0], $a[1])] = 1; if (trim($a[2]) === '' || trim($a[3]) === '') fail("$pid: $a[0] empty");
            if ($id && isset($cur[$id][2], $cur[$id][3]) && $cur[$id][2] === $a[2] && $cur[$id][3] === $a[3]) { $n['attrs same']++; continue; }
            $n[$id && isset($cur[$id]) ? 'attrs change' : 'attrs add']++; $p['attrs'][] = array('aid' => $id, 'key' => $k, 'name' => $a[0], 'ru' => $a[2], 'uk' => $a[3]); }
        foreach ($c['del'] as $a) { $k = attr_pair_key($a[0], $a[1]); $d = isset($ix[$k]) ? $ix[$k] : (isset($ixe[$k]) ? $ixe[$k] : 0); if ($d && isset($cur[$d])) { $p['del'][] = $d; $n['del']++; } }
        foreach (array(2, 3) as $l) if (isset($c['desc'][$l]) && oc_plain($s['desc'][$l]) !== $c['desc'][$l]) $p['desc'][$l] = $c['desc'][$l];
        $have = $c['main'] !== '' && $c['main'] !== $s['image'] ? array() : array($s['image']); foreach ($s['images'] as $r) $have[] = $r['image'];
        if ($c['main'] !== '' && $c['main'] !== $s['image']) $p['main'] = $c['main'];
        foreach ($c['extra'] as $x) if (!in_array($x, $have, true) && $x !== $c['main']) $p['extra'][] = $x;
        foreach (array_filter(array_merge(array($p['main']), $p['extra'])) as $x) if (!is_file($img . $x)) fail("$pid: no file $x");
        $n['texts'] += count($p['desc']); $n['main'] += $p['main'] !== ''; $n['extra'] += count($p['extra']);
        if ($p['desc'] || $p['attrs'] || $p['del'] || $p['main'] || $p['extra']) { $P[$pid] = $p; $n['cards']++; }
    }
    file_put_contents("$dir/plan_{$m->db_name}.json", json_encode(array('db' => $m->db_name, 'new' => $new, 'cards' => $P), JSON_UNESCAPED_UNICODE));
    say($m->db_name . ' ' . json_encode($n) . ', new attributes ' . count($new)); foreach ($new as $a) say("  $a[0] / $a[1]"); exit;
}
if ($cmd !== 'apply') fail('plan | apply | rollback');
$PL = json_decode(file_get_contents("$dir/plan_{$m->db_name}.json"), true); if (!$PL || $PL['db'] !== $m->db_name) fail('no plan for this DB');
q($m, 'START TRANSACTION');
try {
    $before = array(); foreach ($PL['cards'] as $pid => $c) { $s = card_state($m, (int)$pid); if ($s != $c['before']) throw new RuntimeException("card $pid changed after the plan"); $before[$pid] = $s; }
    $jf = "$dir/before_{$m->db_name}_" . date('Ymd_His') . '.json'; if (!file_put_contents($jf, json_encode($before, JSON_UNESCAPED_UNICODE))) throw new RuntimeException('journal not written');
    $new = array(); foreach ($PL['new'] as $k => $a) $new[$k] = attr_create($m, $a[0], $a[1], isset($a[2]) && $a[2] === 'ext' ? attr_group_ext($m) : ATTR_GROUP_ID); $n = 0;
    foreach ($PL['cards'] as $pid => $c) { $pid = (int)$pid;
        foreach ($c['desc'] as $l => $h) q($m, "UPDATE oc_product_description SET description=" . e($m, oc($h)) . " WHERE product_id=$pid AND language_id=" . (int)$l);
        foreach ($c['del'] as $a) q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=" . (int)$a);
        foreach ($c['attrs'] as $a) { $aid = $a['aid'] ?: $new[$a['key']]; q($m, "DELETE FROM oc_product_attribute WHERE product_id=$pid AND attribute_id=$aid AND language_id IN (2,3)"); attr_write_row($m, $pid, $aid, $a['ru'], $a['uk']); $n++; }
        $so = 0; foreach ($c['before']['images'] as $r) $so = max($so, (int)$r['sort_order']);
        if ($c['main'] !== '') q($m, "UPDATE oc_product SET image=" . e($m, $c['main']) . " WHERE product_id=$pid");
        foreach ($c['extra'] as $x) q($m, "INSERT INTO oc_product_image SET product_id=$pid, image=" . e($m, $x) . ", sort_order=" . (++$so));
    }
    foreach ($PL['cards'] as $pid => $c) { $s = card_state($m, (int)$pid); $have = array(); foreach ($s['attrs'] as $r) $have[(int)$r['attribute_id']][(int)$r['language_id']] = oc_plain($r['text']); // read everything back
        foreach ($c['desc'] as $l => $h) if (oc_plain($s['desc'][$l]) !== $h) throw new RuntimeException("$pid: text $l differs after the write");
        foreach ($c['attrs'] as $a) { $aid = $a['aid'] ?: $new[$a['key']]; if (!isset($have[$aid][2], $have[$aid][3]) || $have[$aid][2] !== $a['ru'] || $have[$aid][3] !== $a['uk']) throw new RuntimeException("$pid: $a[name] differs after the write"); }
        if (count($s['images']) !== count($c['before']['images']) + count($c['extra'])) throw new RuntimeException("$pid: photo rows"); }
    q($m, 'COMMIT');
} catch (Throwable $x) { q($m, 'ROLLBACK'); fail($x->getMessage()); }
say($m->db_name . ': ' . count($PL['cards']) . " cards, $n attribute rows, " . count($new) . " new attributes, journal $jf");
