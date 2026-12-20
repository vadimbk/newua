<?php
/**
 * Make square 500x500 thumbnails of main product photos for the eSputnik
 * recommendation feeds (UniXML profiles product_rec_ua / product_rec_ru).
 *
 * The feeds' custom code (html/system/unixml/product_rec_ua|ru/ExportCustomXml)
 * only swaps the original photo for an existing thumbnail; it never makes one,
 * because making thousands inside the web request exceeds the server timeout.
 * Run this script from cron right before the feeds are generated.
 *
 * The thumbnail path and look are the same as OpenCart model/tool/image resize():
 *   image/cache/<path without extension>-500x500.<extension>, photo fitted into
 *   the square with white padding. Existing up-to-date thumbnails are kept.
 *
 * Usage (PHP 7.4 only):
 *   /usr/local/lsws/lsphp74/bin/php make_thumbs.php <site html root> [--dry-run]
 *   e.g. /var/www/radio-shop.com.ua/html
 */

if ($argc < 2) {
	fwrite(STDERR, "Usage: php make_thumbs.php <site html root> [--dry-run]\n");
	exit(1);
}

$root = rtrim($argv[1], '/');
$dry_run = in_array('--dry-run', $argv, true);
$size = 500;

if (!is_file($root . '/config.php')) {
	fwrite(STDERR, "No config.php in $root\n");
	exit(1);
}

require $root . '/config.php';
require_once $root . '/system/library/image.php';

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT);
if ($db->connect_errno) {
	fwrite(STDERR, 'DB connect error: ' . $db->connect_error . "\n");
	exit(1);
}
$db->set_charset('utf8mb4');

$result = $db->query("SELECT DISTINCT image FROM " . DB_PREFIX . "product WHERE status = 1 AND image <> ''");

$stat = array('photos' => 0, 'up_to_date' => 0, 'made' => 0, 'no_original' => 0, 'not_jpg_png' => 0, 'failed' => 0);
$failed = array();

while ($row = $result->fetch_row()) {
	$rel = $row[0];
	$stat['photos']++;

	$src = DIR_IMAGE . $rel;
	$dot = strrpos($rel, '.');

	if ($dot === false || !is_file($src)) {
		$stat['no_original']++;
		continue;
	}

	$new = DIR_IMAGE . 'cache/' . substr($rel, 0, $dot) . '-' . $size . 'x' . $size . substr($rel, $dot);

	if (is_file($new) && filesize($new) > 0 && filemtime($new) >= filemtime($src)) {
		$stat['up_to_date']++;
		continue;
	}

	$info = @getimagesize($src);
	$ext = strtolower(substr($rel, $dot + 1));

	if (!$info || !in_array($info[2], array(IMAGETYPE_JPEG, IMAGETYPE_PNG), true) || !in_array($ext, array('jpg', 'jpeg', 'png'), true)) {
		$stat['not_jpg_png']++;
		continue;
	}

	if ($dry_run) {
		$stat['made']++;
		continue;
	}

	$dir = dirname($new);
	if (!is_dir($dir)) {
		@mkdir($dir, 0777, true);
	}

	$image = new Image($src);
	$image->resize($size, $size);
	$image->save($new);

	clearstatcache(true, $new);
	if (is_file($new) && filesize($new) > 0) {
		$stat['made']++;
	} else {
		$stat['failed']++;
		$failed[] = $rel;
	}
}

echo date('Y-m-d H:i:s') . ($dry_run ? ' DRY RUN' : '') . ' ' . json_encode($stat) . "\n";

foreach (array_slice($failed, 0, 20) as $rel) {
	echo "  failed: $rel\n";
}
