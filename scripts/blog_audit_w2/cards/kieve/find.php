<?php
// Usage: php find.php <config.php> ; read-only list of the misspelled phrase in product descriptions
require $argv[1];
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT);
$db->set_charset('utf8mb4');
$needle = "\u{043F}\u{043E} \u{041A}\u{0438}\u{0435}\u{0432}\u{0435}";
$cols = array();
$r = $db->query("SHOW COLUMNS FROM oc_product_description");
while ($c = $r->fetch_assoc()) if (preg_match('/char|text/', $c['Type'])) $cols[] = $c['Field'];
foreach ($cols as $c) {
  $r = $db->query("SELECT product_id, language_id, `$c` v FROM oc_product_description WHERE `$c` LIKE '%" . $db->real_escape_string($needle) . "%' ORDER BY product_id, language_id");
  while ($x = $r->fetch_assoc()) {
    $p = mb_stripos($x['v'], $needle);
    echo $x['product_id'], "\t", $x['language_id'], "\t", $c, "\t", mb_substr_count(mb_strtolower($x['v']), mb_strtolower($needle)), "\t", str_replace(array("\n", "\r", "\t"), ' ', mb_substr($x['v'], max(0, $p - 60), 110)), "\n";
  }
}
