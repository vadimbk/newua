<?php
/* Owner's yes of 2026-12-21 to the errors found on the way: AJAX language, home block, "1-3 days" in categories, FAQ 115, sitemap URL.
   usage: apply_found.php <site root> <backup dir> [--apply] */
list(, $root, $bak) = $argv; $apply = in_array('--apply', $argv); require "$root/html/config.php"; mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$snip = <<<'S'
		// An AJAX call goes to index.php without /uk and a cached page leaves no language in the session,
		// so the language comes from the page the call was made on ("/" and "/uk" are Ukrainian).
		if (isset($this->request->server['HTTP_X_REQUESTED_WITH']) && strtolower($this->request->server['HTTP_X_REQUESTED_WITH']) == 'xmlhttprequest' && !empty($this->request->server['HTTP_REFERER'])) {
			$referer = parse_url(html_entity_decode($this->request->server['HTTP_REFERER'], ENT_QUOTES, 'UTF-8'));

			if (!empty($referer['host']) && strtolower($referer['host']) == strtolower(preg_replace('/:\d+$/', '', $this->request->server['HTTP_HOST']))) {
				$referer_path = isset($referer['path']) ? $referer['path'] : '/';

				if ($referer_path == '/' || $referer_path == '/uk' || strpos($referer_path, '/uk/') === 0) {
					$referer_code = 'uk-ua';
				} elseif ($referer_path == '/index.php' || strpos($referer_path, '/admin') === 0) {
					$referer_code = '';
				} else {
					$referer_code = 'ru-ru';
				}

				if (array_key_exists($referer_code, $languages)) {
					$code = $referer_code;
				}
			}
		}


S;
$anchor = "\t\tif (!isset(\$this->session->data['language']) || \$this->session->data['language'] != \$code) {"; $files = array();
foreach (array('html', 'storage/modification') as $b) { $f = "$b/catalog/controller/startup/startup.php"; $t = file_get_contents("$root/$f"); if (strpos($t, '$referer_code') !== false) continue;
  if (substr_count($t, $anchor) != 1) die("anchor $f\n"); $nl = strpos($t, "\r\n") !== false ? "\r\n" : "\n"; $files[$f] = str_replace($anchor, str_replace("\n", $nl, $snip) . $anchor, $t); }
$d = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $d->set_charset('utf8'); $P = DB_PREFIX; $log = array(); $ins = array();
$row = function ($t, $c, $w, $old, $new) use (&$log, $P) { if ($old !== $new) $log[] = array($P . $t, $c, $w, $old, $new); };
$v = $d->query("SELECT setting v FROM {$P}module WHERE module_id=47")->fetch_assoc()['v']; $o = json_decode($v);
$f = strpos($v, '\\u04') === false ? JSON_UNESCAPED_UNICODE : 0; if (strpos($v, '\\/') === false) $f |= JSON_UNESCAPED_SLASHES; if (json_encode($o, $f) !== $v) die("module 47: JSON does not round-trip\n");
$o->module_description->{'3'}->description = strtr($o->module_description->{'3'}->description, array('Не знаєте що обрати' => 'Не знаєте, що обрати', 'Необхідна закупівля на&lt;br /&gt;' => 'Потрібна закупівля для&lt;br /&gt;', "\nпідприємство? - Це до нас" => "\nпідприємства? - Це до нас", 'лояльних Покупців' => 'постійних покупців', 'наших Клієнтів зазначають' => 'наших клієнтів відзначають'));
$row('module', 'setting', 'module_id=47', $v, json_encode($o, $f));
$dash = '\x{2013}\x{2014}-'; $term = function ($s, $l) use ($dash) { $w = $l == 3 ? 'днів' : 'дней';
  return preg_replace("/(?<!\\d)(?<![\\d.,]\\s)1(\\s?(?:[$dash]|&ndash;)\\s?)3(\\s+|&nbsp;)(?:дні|днів|дня|дней)(?!\\p{L})/u", '3${1}5${2}' . $w, $s); };
foreach ($d->query("SELECT category_id i,language_id l,meta_title,meta_description,description FROM {$P}category_description WHERE language_id IN(2,3)")->fetch_all(MYSQLI_ASSOC) as $r) foreach (array('meta_title', 'meta_description', 'description') as $c) $row('category_description', $c, "category_id=$r[i] AND language_id=$r[l]", (string)$r[$c], $term((string)$r[$c], $r['l']));
foreach ($d->query("SELECT faq_id i,language_id l,answer FROM {$P}seo_faq_description WHERE faq_id IN(58,115)")->fetch_all(MYSQLI_ASSOC) as $r) $row('seo_faq_description', 'answer', "faq_id=$r[i] AND language_id=$r[l]", $r['answer'], strtr($term($r['answer'], $r['l']), array('що є в наявності' => 'що є в продажу')));
foreach (array(2, 3) as $l) if (!$d->query("SELECT 1 FROM {$P}seo_url WHERE language_id=$l AND (query='information/sitemap' OR keyword='sitemap')")->num_rows) $ins[] = $l;
$n = array(); foreach ($log as $l) { $n[$l[0] . '.' . $l[1]] = 1 + (isset($n[$l[0] . '.' . $l[1]]) ? $n[$l[0] . '.' . $l[1]] : 0); if ($l[0] != "{$P}module") { preg_match_all("/.{0,22}3\\s?(?:[$dash]|&ndash;)\\s?5(?:\\s+|&nbsp;)дн\\p{L}+|що є в продажу/u", $l[4], $m); $S[$l[1] . ' ' . preg_replace('/^.*(?=.{16}3)/u', '', $m[0][0])] = 1; } }
echo DB_DATABASE, ': files ', count($files), ', rows ', json_encode($n), ', sitemap URLs ', count($ins), "\n"; if (!$apply) { if (!empty($S)) echo '  ', implode("\n  ", array_keys($S)), "\n"; exit; }
$j = "$bak/db_found.json"; if (is_file($j)) die("backup exists\n"); file_put_contents($j, json_encode(array('rows' => $log, 'inserted_seo_url_languages' => $ins), JSON_UNESCAPED_UNICODE));
foreach ($files as $k => $t) { $c = "$bak/found/$k"; if (!is_dir(dirname($c))) mkdir(dirname($c), 0775, true); copy("$root/$k", $c); file_put_contents("$root/$k.new", $t); exec(PHP_BINARY . ' -l ' . escapeshellarg("$root/$k.new"), $x, $e); if ($e) die("syntax $k\n"); file_put_contents("$root/$k", $t); unlink("$root/$k.new"); }
$d->begin_transaction(); foreach ($log as $l) { $d->query("UPDATE `$l[0]` SET `$l[1]`='" . $d->real_escape_string($l[4]) . "' WHERE $l[2]"); if ($d->affected_rows != 1) { $d->rollback(); die("affected {$d->affected_rows} $l[2]\n"); } }
foreach ($ins as $l) $d->query("INSERT INTO {$P}seo_url (store_id,language_id,query,keyword) VALUES (0,$l,'information/sitemap','sitemap')"); $d->commit(); echo "APPLIED\n";
