<?php /** long_names_fix.php <config.php>: two attribute names of the first write were longer than the 64 characters of the column and got cut; short names, the double joined. lsphp74, ls 2026-12-21, one time */
require $argv[1]; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT); $m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $m->set_charset('utf8'); if (DB_DATABASE !== 'ls') exit("ls only\n");
$n = array(6199 => array('Косвенное измерение, разделенный треугольник', 'Непряме вимірювання, розділений трикутник'), 6200 => array('Косвенное измерение, двойной треугольник', 'Непряме вимірювання, подвійний трикутник'));
$m->begin_transaction();
foreach ($n as $id => $p) foreach (array(2, 3) as $i => $l) { $s = $m->prepare('UPDATE oc_attribute_description SET name=? WHERE attribute_id=? AND language_id=? AND CHAR_LENGTH(name)=64'); $s->bind_param('sii', $p[$i], $id, $l); $s->execute(); echo $id, ' ', $l, ': ', $s->affected_rows, "\n"; }
$m->query('UPDATE oc_product_attribute SET attribute_id=6200 WHERE attribute_id=6693'); echo 'moved ', $m->affected_rows, "\n";
$m->query('DELETE FROM oc_attribute WHERE attribute_id=6693'); $m->query('DELETE FROM oc_attribute_description WHERE attribute_id=6693'); $m->commit();
