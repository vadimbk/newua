<?php
/** повинен -> мусить / має in the stored texts: the Ukrainian field messages of the Simple checkout settings, the privacy policy (20) and the offer (22). See fix_povynno.py.
 * Usage: lsphp74 fix_povynno_db.php <site root> [--apply] */
$root = rtrim($argv[1] ?? '', '/'); require "$root/html/config.php";
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $db->set_charset('utf8mb4');
const R = array('Користувач повинен припинити' => 'Користувач мусить припинити',
    'Покупець повинен у присутності' => 'Покупець мусить у присутності', 'Продавець не повинен отримувати' => 'Продавець не мусить отримувати');
$rows = array();
foreach ($db->query("SELECT setting_id id, value v FROM " . DB_PREFIX . "setting WHERE value LIKE '%повин%'") as $r) $rows[] = array('setting', 'value', 'setting_id = ' . (int)$r['id'], $r['v']);
foreach ($db->query("SELECT information_id i, language_id l, description v FROM " . DB_PREFIX . "information_description WHERE description LIKE '%повин%'") as $r)
    $rows[] = array('information_description', 'description', 'information_id = ' . (int)$r['i'] . ' AND language_id = ' . (int)$r['l'], $r['v']);
$todo = array();
foreach ($rows as $r) {
    $new = strtr($r[3], R);
    if ($r[0] === 'setting') $new = preg_replace('/("uk_ua":"[^"]*?)повин(?:но|ен) бути/u', '$1має бути', $new);
    if (preg_match('/повин/u', $new)) { fwrite(STDERR, "unknown form left in {$r[0]} {$r[2]}\n"); exit(1); }
    if ($r[0] === 'setting' && json_decode($new) === null && json_decode($r[3]) !== null) { fwrite(STDERR, "json broken\n"); exit(1); }
    echo "{$r[0]} {$r[2]}: ", mb_strlen($r[3]) - mb_strlen($new) === 0 ? 'same length' : 'length ' . (mb_strlen($new) - mb_strlen($r[3])), "\n"; $todo[] = array($r, $new);
}
if (!$todo) { echo "nothing to do\n"; exit(0); }
if (!in_array('--apply', $argv, true)) exit(0);
$b = '/var/www/radio-shop.com.ua/save/povynno_db_' . DB_DATABASE . '_' . date('Ymd_His') . '.json'; $j = json_encode($rows, JSON_UNESCAPED_UNICODE);
if (!$j || file_put_contents($b, $j) !== strlen($j)) exit(1);
$db->begin_transaction();
foreach ($todo as $t) { list($r, $new) = $t; $st = $db->prepare("UPDATE " . DB_PREFIX . "{$r[0]} SET {$r[1]} = ? WHERE {$r[2]} AND {$r[1]} = ?"); $st->bind_param('ss', $new, $r[3]);
    if (!$st->execute() || $st->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "rolled back at {$r[0]} {$r[2]}\n"); exit(1); } }
$db->commit(); echo "applied, backup $b\n";
