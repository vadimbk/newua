<?php
/**
 * Write the brand page text, FAQ, title and meta description into oc_manufacturer_description.
 *
 * Folder scripts/brand_seo/<brand>/: ru.tsv and uk.tsv (id<TAB>text), layout.html, own or the common one ({{id}} placeholders,
 * {{faq}} = q1/a1, q2/a2...), sameas.txt (official pages of the brand, one per line), links.tsv (marker<TAB>seo_url query; [A]text[/A] becomes a link).
 *
 * Usage (lsphp74): install.php --root=/var/www/<site> --brand=cynel --name=Cynel [--apply]
 */
$opts = getopt('', array('root:', 'brand:', 'name:', 'apply'));
$root = rtrim(isset($opts['root']) ? $opts['root'] : '', '/');
$dir = __DIR__ . '/' . basename(isset($opts['brand']) ? $opts['brand'] : '');

if (!is_file($root . '/html/config.php') || empty($opts['brand']) || empty($opts['name']) || !is_file($dir . '/ru.tsv')) {
	exit("usage: --root=<site root> --brand=<folder> --name=<brand name> [--apply]\n");
}

require $root . '/html/config.php';

mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE);
$db->set_charset('utf8');

function read_tsv($file) {
	$rows = array();

	foreach (file($file, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $line) {
		list($id, $text) = explode("\t", $line, 2);
		$rows[$id] = trim($text);
	}

	return $rows;
}

$found = $db->query("SELECT manufacturer_id FROM oc_manufacturer WHERE name = '" . $db->real_escape_string($opts['name']) . "'")->fetch_all(MYSQLI_ASSOC);

if (count($found) != 1) {
	exit("STOP: brand not found or not unique\n");
}

$manufacturer_id = (int)$found[0]['manufacturer_id'];
$links = read_tsv($dir . '/links.tsv');
$languages = array(2 => array('ru', '/'), 3 => array('uk', '/uk/'));
$ids = null;
$rows = array();

foreach ($languages as $language_id => $language) {
	$text = read_tsv($dir . '/' . $language[0] . '.tsv');

	if ($ids !== null && $ids !== array_keys($text)) {
		exit("STOP: ru.tsv and uk.tsv have different ids\n");
	}

	$ids = array_keys($text);

	if (preg_match('/[\x{2010}-\x{2015}\x{2018}-\x{201F}\x{00AB}\x{00BB}\x{2026}]/u', implode(' ', $text))) {
		exit("STOP: typographic quotes or dashes in {$language[0]}.tsv\n");
	}

	foreach ($text as $id => $value) {
		$text[$id] = htmlspecialchars($value, ENT_COMPAT, 'UTF-8');
	}

	foreach ($links as $marker => $query) {
		$url = $db->query("SELECT keyword FROM oc_seo_url WHERE store_id = 0 AND language_id = $language_id AND query = '" . $db->real_escape_string($query) . "'")->fetch_assoc();

		if (!$url) {
			exit("STOP: no url for $query\n");
		}

		$text = str_replace(array("[$marker]", "[/$marker]"), array('<a href="' . $language[1] . $url['keyword'] . '">', '</a>'), $text);
	}

	$faq = '';

	for ($i = 1; isset($text['q' . $i]); $i++) {
		$faq .= '<details class="brand-faq" itemscope itemprop="mainEntity" itemtype="https://schema.org/Question"><summary itemprop="name">' . $text['q' . $i] . '</summary><div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer"><p itemprop="text">' . $text['a' . $i] . "</p></div></details>\n";
	}

	$html = str_replace('{{faq}}', trim($faq), file_get_contents(is_file($dir . '/layout.html') ? $dir . '/layout.html' : __DIR__ . '/layout.html'));

	// Ties the page's Brand markup (@id = page url + #brand) to the official site
	$brand_url = $db->query("SELECT keyword FROM oc_seo_url WHERE store_id = 0 AND language_id = $language_id AND query = 'manufacturer_id=$manufacturer_id'")->fetch_assoc();
	$html .= '<div itemscope itemtype="https://schema.org/Brand" itemid="' . $language[1] . $brand_url['keyword'] . '#brand"><meta itemprop="name" content="' . htmlspecialchars($opts['name'], ENT_COMPAT, 'UTF-8') . '" />';

	foreach (file($dir . '/sameas.txt', FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) as $page) {
		$html .= '<link itemprop="sameAs" href="' . htmlspecialchars($page, ENT_COMPAT, 'UTF-8') . '" />';
	}

	$html .= "</div>\n";

	foreach ($text as $id => $value) {
		$html = str_replace('{{' . $id . '}}', $value, $html);
	}

	if (preg_match('/\{\{|\[\/?[A-Z]\]/', $html)) {
		exit("STOP: unfilled placeholder or link marker, {$language[0]}\n");
	}

	$rows[$language_id] = array(htmlspecialchars($html, ENT_COMPAT, 'UTF-8'), $text['meta'], $text['title']);

	echo $language[0] . ': title ' . mb_strlen($text['title']) . ', meta ' . mb_strlen($text['meta']) . ', text ' . mb_strlen(preg_replace('/\s+/u', ' ', strip_tags(strstr($html, '<div itemscope', true)))) . ', faq ' . ($i - 1) . ' (' . mb_strlen(strip_tags($faq)) . ")\n";
}

if (!isset($opts['apply'])) {
	exit;
}

$backup = $root . '/save/brand_seo';

if (!is_dir($backup)) {
	mkdir($backup, 0750, true);
}

file_put_contents($backup . '/' . basename($opts['brand']) . '_' . date('Ymd_His') . '.json', json_encode($db->query("SELECT * FROM oc_manufacturer_description WHERE manufacturer_id = $manufacturer_id")->fetch_all(MYSQLI_ASSOC), JSON_UNESCAPED_UNICODE));

$db->begin_transaction();
$db->query("DELETE FROM oc_manufacturer_description WHERE manufacturer_id = $manufacturer_id AND language_id IN (2, 3)");
$stmt = $db->prepare("INSERT INTO oc_manufacturer_description SET manufacturer_id = ?, language_id = ?, description = ?, meta_description = ?, meta_keyword = '', custom_title = ?");

foreach ($rows as $language_id => $row) {
	$stmt->bind_param('iisss', $manufacturer_id, $language_id, $row[0], $row[1], $row[2]);
	$stmt->execute();
}

$db->commit();

echo DB_DATABASE . ": brand $manufacturer_id saved\n";
