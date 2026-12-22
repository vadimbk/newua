<?php
/**
 * attr_rename.php <config.php> <ru name> <old uk name> <new uk name> <journal.json>: corrects the UK name of the attribute with exactly this
 * RU/UK pair (an attribute created with a machine-translated UK name). Journal = the old row, for the way back. lsphp74.
 */
require_once __DIR__ . '/../lib/attr_common.php';
list(, $cfg, $ru, $old, $new, $jf) = $argv; $m = db_connect($cfg, false);
$r = rows($m, "SELECT r.attribute_id id FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3
               WHERE r.language_id=2 AND r.name=" . e($m, $ru) . " AND u.name=" . e($m, $old));
if (count($r) !== 1) fail(count($r) . " attributes $ru / $old");
$id = (int)$r[0]['id'];
if (rows($m, "SELECT 1 FROM oc_attribute_description r JOIN oc_attribute_description u ON u.attribute_id=r.attribute_id AND u.language_id=3 WHERE r.language_id=2 AND r.name=" . e($m, $ru) . " AND u.name=" . e($m, $new))) fail("$ru / $new exists already: merge, not rename");
file_put_contents($jf, json_encode(array('db' => $m->db_name, 'attribute_id' => $id, 'language_id' => 3, 'name' => $old), JSON_UNESCAPED_UNICODE)) or fail('journal');
q($m, "UPDATE oc_attribute_description SET name=" . e($m, $new) . " WHERE attribute_id=$id AND language_id=3");
say($m->db_name . ": attribute $id UK name $old -> $new, journal $jf");
