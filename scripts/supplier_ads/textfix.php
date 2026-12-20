<?php
/**
 * Inch signs and quotes in product texts of all suppliers: name, meta_title, meta_description, tag, description
 * (text between tags) and attribute values. Rules: scripts/lib/name_quotes.php.
 * Run it, together with clean.php, right after every import of new products (DMPRO, HOEGERT and other imports
 * that do not apply the rules themselves); the INTERTOOL and GI imports already do.
 *
 * Usage: lsphp74 textfix.php plan|apply|check <ls|prod> <dir>
 *   plan  - plan_<site>.json + review_<site>.txt from live rows
 *   apply - stops when any live value differs from the plan; backup, one transaction, BINARY guard
 *   check - live values equal the plan and a second run changes nothing
 * Edge spaces alone are fixed in name and meta texts, never in attribute values. Values in an unknown stored form
 * are listed as ODD in the review and left as they are.
 */
require __DIR__ . '/../lib/name_quotes.php';
list(, $cmd, $site, $dir) = $argv + array(null, '', '', '');
if (!in_array($cmd, array('plan', 'apply', 'check'), true) || !in_array($site, array('ls', 'prod'), true) || !is_dir($dir)) {
    fwrite(STDERR, "usage: textfix.php plan|apply|check <ls|prod> <dir>\n"); exit(2);
}
function stop($m) { fwrite(STDERR, "STOP: $m\n"); exit(1); }
require '/var/www/' . ($site === 'ls' ? 'ls.' : '') . 'radio-shop.com.ua/html/config.php';
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8mb4');
$file = "$dir/plan_$site.json";
$fields = array('name' => 255, 'meta_title' => 255, 'meta_description' => 255, 'tag' => 0);

/** $fn applied to the plain text of a stored value, written back in the same stored form; null for an unknown form. */
function stored_fix($old, $fn, $skip_trim_only) {
    $plain = html_entity_decode($old, ENT_QUOTES, 'UTF-8');
    $new = $fn($plain);
    if ($new === $plain) return $old;
    if ($skip_trim_only && $new === preg_replace('~^[\s\x{00a0}]+|[\s\x{00a0}]+$~u', '', $plain)) return $old;
    foreach (array(ENT_COMPAT, ENT_QUOTES) as $fl) foreach (array('&#039;', '&#39;') as $ap) {
        $enc = function ($x) use ($fl, $ap) { return str_replace('&#039;', $ap, htmlspecialchars($x, $fl, 'UTF-8')); };
        if ($enc($plain) === $old) return $enc($new);
    }
    if ($plain === $old) return $new;
    return null;
}
/** Cut a stored meta text to $max characters without breaking an entity. */
function cut_stored($s, $max) {
    if (mb_strlen($s, 'UTF-8') <= $max) return $s;
    $s = mb_substr($s, 0, $max, 'UTF-8'); $a = strrpos($s, '&');
    if ($a !== false && strpos($s, ';', $a) === false) $s = substr($s, 0, $a);
    return rtrim($s);
}
function build($db, $fields, &$odd) {
    $plan = array('field' => array(), 'attr' => array()); $odd = array();
    $q = $db->query("SELECT product_id, language_id, name, meta_title, meta_description, tag, description FROM oc_product_description
        WHERE language_id IN (2, 3) ORDER BY product_id, language_id", MYSQLI_USE_RESULT);
    while ($r = $q->fetch_assoc()) {
        foreach ($fields as $f => $max) {
            $n = stored_fix((string)$r[$f], $f === 'tag' ? 'fix_text_quotes' : 'fix_name_quotes', false);
            if ($n === null) { $odd[] = "$r[product_id]/$r[language_id]/$f: $r[$f]"; continue; }
            if ($max) $n = cut_stored($n, $max);
            if ($n !== $r[$f]) $plan['field'][] = array((int)$r['product_id'], (int)$r['language_id'], $f, $r[$f], $n);
        }
        $n = fix_desc_inches((string)$r['description']);
        if ($n !== $r['description']) $plan['field'][] = array((int)$r['product_id'], (int)$r['language_id'], 'description', $r['description'], $n);
    }
    $q->free();
    $q = $db->query("SELECT product_id, attribute_id, language_id, text FROM oc_product_attribute WHERE language_id IN (2, 3)
        ORDER BY product_id, attribute_id, language_id", MYSQLI_USE_RESULT);
    while ($r = $q->fetch_row()) {
        $n = stored_fix($r[3], 'fix_name_quotes', true);
        if ($n === null) $odd[] = "$r[0]/$r[1]/$r[2] attribute: $r[3]";
        elseif ($n !== $r[3]) $plan['attr'][] = array((int)$r[0], (int)$r[1], (int)$r[2], $r[3], $n);
    }
    $q->free();
    return $plan;
}
function live_field($db, $u) {
    $r = $db->query("SELECT `$u[2]` FROM oc_product_description WHERE product_id=$u[0] AND language_id=$u[1]")->fetch_row(); return $r ? $r[0] : null;
}
function live_attr($db, $u) {
    $r = $db->query("SELECT text FROM oc_product_attribute WHERE product_id=$u[0] AND attribute_id=$u[1] AND language_id=$u[2]")->fetch_row(); return $r ? $r[0] : null;
}
function changed_spots($a, $b) {
    // the changed text pieces between tags, for the review
    $sa = preg_split('~(<[^>]*>|&lt;.*?&gt;)~s', $a); $sb = preg_split('~(<[^>]*>|&lt;.*?&gt;)~s', $b);
    $out = array();
    if (count($sa) !== count($sb)) return array(array($a, $b));
    foreach ($sa as $k => $t) if ($t !== $sb[$k]) $out[] = array(trim(preg_replace('~\s+~u', ' ', $t)), trim(preg_replace('~\s+~u', ' ', $sb[$k])));
    return $out;
}

if ($cmd === 'plan') {
    $plan = build($db, $fields, $odd);
    file_put_contents($file, json_encode($plan, JSON_UNESCAPED_UNICODE));
    $w = fopen("$dir/review_$site.txt", 'w'); $count = array();
    foreach ($plan['field'] as $u) {
        $count[$u[2]] = ($count[$u[2]] ?? 0) + 1;
        foreach (changed_spots($u[3], $u[4]) as $c) fwrite($w, "$u[0]/$u[1] $u[2]: $c[0]\n      -> $c[1]\n");
    }
    foreach ($plan['attr'] as $u) fwrite($w, "$u[0]/$u[1]/$u[2] attribute: $u[3]  ->  $u[4]\n");
    foreach ($odd as $o) fwrite($w, "ODD $o\n");
    $cards = array_unique(array_merge(array_column($plan['field'], 0), array_column($plan['attr'], 0)));
    echo "$site: ", json_encode($count + array('attribute' => count($plan['attr']))), ', cards ', count($cards), ', unknown form ', count($odd), "\n";
    exit(0);
}
$plan = json_decode((string)@file_get_contents($file), true);
if (!$plan) stop("no plan $file");
$bad = array(); $same = 0;
foreach ($plan['field'] as $u) {
    if (!isset($fields[$u[2]]) && $u[2] !== 'description') stop('bad field ' . $u[2]);
    $v = live_field($db, $u); if ($v === $u[4]) $same++; elseif ($v !== $u[3]) $bad[] = "$u[0]/$u[1]/$u[2]";
}
foreach ($plan['attr'] as $u) { $v = live_attr($db, $u); if ($v === $u[4]) $same++; elseif ($v !== $u[3]) $bad[] = "A$u[0]/$u[1]/$u[2]"; }
$total = count($plan['field']) + count($plan['attr']);
if ($cmd === 'check') {
    $again = build($db, $fields, $odd);
    echo "$site: rows $total, equal the plan $same, differ ", count($bad), ' ', implode(' ', array_slice($bad, 0, 10)),
        '; second run would change ', count($again['field']) + count($again['attr']), "\n";
    exit($bad || $same !== $total || $again['field'] || $again['attr'] ? 1 : 0);
}
if (!$total) { echo "$site: nothing to write\n"; exit(0); }
if ($bad || $same) stop("$site: differ " . count($bad) . ', already new ' . $same . ' ' . implode(' ', array_slice($bad, 0, 10)) . ' - rebuild the plan');
$bk = "$dir/backup_{$site}_" . date('Ymd_His') . '.json';
$j = json_encode($plan, JSON_UNESCAPED_UNICODE);
if ($j === false || file_put_contents($bk, $j) !== strlen($j)) stop('backup failed');
$db->begin_transaction();
foreach ($plan['field'] as $u) {
    $s = $db->prepare("UPDATE oc_product_description SET `$u[2]`=? WHERE product_id=? AND language_id=? AND BINARY `$u[2]`=BINARY ?");
    $s->bind_param('siis', $u[4], $u[0], $u[1], $u[3]); $s->execute();
    if ($s->affected_rows !== 1) { $db->rollback(); stop("rolled back at $u[0]/$u[1]/$u[2]"); }
}
$s = $db->prepare("UPDATE oc_product_attribute SET text=? WHERE product_id=? AND attribute_id=? AND language_id=? AND BINARY text=BINARY ?");
foreach ($plan['attr'] as $u) {
    $s->bind_param('siiis', $u[4], $u[0], $u[1], $u[2], $u[3]); $s->execute();
    if ($s->affected_rows !== 1) { $db->rollback(); stop("rolled back at A$u[0]/$u[1]/$u[2]"); }
}
$db->commit();
echo "$site: written $total rows, backup $bk\n";
