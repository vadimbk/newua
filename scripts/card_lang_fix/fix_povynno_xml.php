<?php
/** повинно / повинен -> має in the XML of the Nova Poshta OCMOD (its Ukrainian language strings), see fix_povynno.py. Usage: lsphp74 fix_povynno_xml.php <site root> [--apply] */
$root = rtrim($argv[1] ?? '', '/'); require "$root/html/config.php";
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $db->set_charset('utf8');
$r = $db->query("SELECT modification_id, xml FROM " . DB_PREFIX . "modification WHERE xml LIKE '%повин%'")->fetch_all(MYSQLI_ASSOC);
if (!$r) { echo "nothing to do\n"; exit(0); }
if (count($r) !== 1) { fwrite(STDERR, "more than one module\n"); exit(1); }
$new = preg_replace('/(?<=Відділення |Поштовий індекс )повин(?:но|ен) (?=бути|містити)/u', 'має ', $r[0]['xml'], -1, $n); echo "replacements $n\n";
if (strpos($new, 'повин') !== false) { fwrite(STDERR, "unknown form left\n"); exit(1); }
if (!in_array('--apply', $argv, true)) exit(0);
$b = '/var/www/radio-shop.com.ua/save/povynno_xml_' . DB_DATABASE . '_' . date('Ymd_His') . '.xml'; if (file_put_contents($b, $r[0]['xml']) !== strlen($r[0]['xml'])) exit(1);
$st = $db->prepare("UPDATE " . DB_PREFIX . "modification SET xml = ? WHERE modification_id = ?"); $st->bind_param('si', $new, $r[0]['modification_id']);
if (!$st->execute() || $db->query("SELECT xml FROM " . DB_PREFIX . "modification WHERE modification_id = {$r[0]['modification_id']}")->fetch_row()[0] !== $new) { fwrite(STDERR, "write failed\n"); exit(1); }
echo "applied, backup $b\n";
