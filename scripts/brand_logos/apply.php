<?php
/**
 * Set oc_manufacturer.image from map.tsv (manufacturer_id, name, image path under html/image/).
 * A row is applied only when id and name match the DB and the file exists. Old values are saved first.
 *
 * Usage (lsphp74): apply.php --root=/var/www/<site> [--apply]
 */
$opts = getopt('', array('root:', 'apply'));
$root = rtrim(isset($opts['root']) ? $opts['root'] : '', '/');

if (!is_file($root . '/html/config.php')) {
	exit("usage: --root=<site root> [--apply]\n");
}

require $root . '/html/config.php';

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');

$current = array();

foreach ($db->query("SELECT manufacturer_id, name, image FROM oc_manufacturer") as $row) {
	$current[$row['manufacturer_id']] = $row;
}

$todo = array();
$skipped = 0;

foreach (file(__DIR__ . '/map.tsv', FILE_IGNORE_NEW_LINES) as $line) {
	list($id, $name, $image) = explode("\t", $line);

	if (!isset($current[$id]) || $current[$id]['name'] !== $name || !is_file(DIR_IMAGE . $image)) {
		echo "skip $id $name\n";
		$skipped++;
	} elseif ($current[$id]['image'] !== $image) {
		$todo[$id] = $image;
	}
}

echo DB_DATABASE . ': to update ' . count($todo) . ", skipped $skipped\n";

if (!isset($opts['apply']) || !$todo) {
	exit;
}

$backup = $root . '/save/brand_logos_' . date('Ymd');

if (!is_dir($backup)) {
	mkdir($backup, 0750, true);
}

file_put_contents($backup . '/manufacturer_image_' . date('His') . '.json', json_encode(array_values(array_intersect_key($current, $todo)), JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));

$db->begin_transaction();
$stmt = $db->prepare("UPDATE oc_manufacturer SET image = ? WHERE manufacturer_id = ?");

foreach ($todo as $id => $image) {
	$stmt->bind_param('si', $image, $id);
	$stmt->execute();
}

$db->commit();

echo 'images now set: ' . $db->query("SELECT COUNT(*) FROM oc_manufacturer WHERE image <> ''")->fetch_row()[0] . "\n";
