<?php
/**
 * Popular brands slider at the bottom of the home page: a banner with brand logos and links
 * (Design > Banners) shown by the theme carousel module below the company text.
 * Logos and links are read from the DB; rerun after changing the list.
 *
 * Usage (lsphp74): popular_block.php --root=/var/www/<site> [--apply]
 */
$opts = getopt('', array('root:', 'apply'));
$root = rtrim(isset($opts['root']) ? $opts['root'] : '', '/');

if (!is_file($root . '/html/config.php')) {
	exit("usage: --root=<site root> [--apply]\n");
}

require $root . '/html/config.php';

$brands = array('Cynel', 'UNI-T', 'Tcom', 'Proskit', 'INTERTOOL', 'Zhongdi', 'YATO', 'HOEGERT');
$prefixes = array(2 => '', 3 => '/uk');

$name = 'Popular brands (home)';

mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');

$images = array();

foreach ($prefixes as $language_id => $prefix) {
	foreach ($brands as $sort_order => $brand) {
		$row = $db->query("SELECT m.manufacturer_id, m.name, m.image, s.keyword FROM oc_manufacturer m JOIN oc_seo_url s ON (s.query = CONCAT('manufacturer_id=', m.manufacturer_id) AND s.store_id = 0 AND s.language_id = " . $language_id . ") WHERE m.name = '" . $db->real_escape_string($brand) . "'")->fetch_assoc();

		if (!$row || !$row['image'] || !is_file(DIR_IMAGE . $row['image'])) {
			exit("STOP: no link or logo for $brand, language $language_id\n");
		}

		$images[] = array($language_id, $row['name'], $prefix . '/' . $row['keyword'], $row['image'], $sort_order);
	}
}

$banner = $db->query("SELECT banner_id FROM oc_banner WHERE name = '" . $name . "'")->fetch_assoc();
$module = $db->query("SELECT module_id FROM oc_module WHERE code = 'carousel' AND name = '" . $name . "'")->fetch_assoc();
$layout_id = (int)$db->query("SELECT layout_id FROM oc_layout_route WHERE route = 'common/home' AND store_id = 0")->fetch_assoc()['layout_id'];

echo DB_DATABASE . ': banner ' . ($banner ? $banner['banner_id'] : 'new') . ', module ' . ($module ? $module['module_id'] : 'new') . ", layout $layout_id, images " . count($images) . "\n";

if (!isset($opts['apply'])) {
	exit;
}

$db->begin_transaction();

if ($banner) {
	$banner_id = (int)$banner['banner_id'];
	$db->query("DELETE FROM oc_banner_image WHERE banner_id = " . $banner_id);
} else {
	$db->query("INSERT INTO oc_banner SET name = '" . $name . "', status = 1");
	$banner_id = $db->insert_id;
}

$stmt = $db->prepare("INSERT INTO oc_banner_image SET banner_id = ?, language_id = ?, title = ?, link = ?, image = ?, sort_order = ?");

foreach ($images as $image) {
	$stmt->bind_param('iisssi', $banner_id, $image[0], $image[1], $image[2], $image[3], $image[4]);
	$stmt->execute();
}

if (!$module) {
	$setting = json_encode(array('name' => $name, 'banner_id' => (string)$banner_id, 'width' => '300', 'height' => '130', 'status' => '1'));
	$db->query("INSERT INTO oc_module SET name = '" . $name . "', code = 'carousel', setting = '" . $db->real_escape_string($setting) . "'");
	$module_id = $db->insert_id;
	$db->query("INSERT INTO oc_layout_module SET layout_id = " . $layout_id . ", code = 'carousel." . $module_id . "', position = 'content_bottom', sort_order = 2");
}

$db->commit();

echo "done\n";
