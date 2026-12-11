<?php
/**
 * Offline replica of admin/controller/marketplace/modification::refresh() (OpenCart 3.0.2.0).
 *
 * Builds the OCMOD cache into an output directory WITHOUT touching the site, so the result can be
 * diffed against storage/modification before and after a base-file or module-XML change.
 * The algorithm (system/modification.xml, system/*.ocmod.xml, enabled oc_modification rows ORDER BY name,
 * line-based search/add, regex, ignoreif, error=abort|skip|other) is copied from the admin controller.
 *
 * Usage (always lsphp74):
 *   lsphp74 scripts/ocmod_refresh_replica.php --root=/var/www/ls.radio-shop.com.ua --out=/path/to/empty/dir
 *   diff -r --exclude=index.html <out> <root>/storage/modification
 */

$opts = getopt('', array('root:', 'out:'));
if (empty($opts['root']) || empty($opts['out'])) {
    fwrite(STDERR, "usage: --root=<site root> --out=<output dir>\n");
    exit(2);
}
$root = rtrim($opts['root'], '/');
$out = rtrim($opts['out'], '/') . '/';
if (realpath($out) !== false && realpath($out) === realpath($root . '/storage/modification')) {
    fwrite(STDERR, "refusing to write into the live storage/modification\n");
    exit(2);
}
if (!is_dir($out) && !mkdir($out, 0777, true)) {
    fwrite(STDERR, "cannot create $out\n");
    exit(2);
}

require $root . '/html/admin/config.php';

$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, defined('DB_PORT') ? DB_PORT : 3306);
$db->set_charset('utf8');

$log = array();
$xml = array();
$xml[] = file_get_contents(DIR_SYSTEM . 'modification.xml');
$files = glob(DIR_SYSTEM . '*.ocmod.xml');
if ($files) {
    foreach ($files as $file) {
        $xml[] = file_get_contents($file);
    }
}
$res = $db->query("SELECT * FROM `" . DB_PREFIX . "modification` ORDER BY name");
foreach ($res as $result) {
    if ($result['status']) {
        $xml[] = $result['xml'];
    }
}

$modification = array();
$original = array();

foreach ($xml as $xml) {
    if (empty($xml)) {
        continue;
    }

    $dom = new DOMDocument('1.0', 'UTF-8');
    $dom->preserveWhiteSpace = false;
    $dom->loadXml($xml);

    $log[] = 'MOD: ' . $dom->getElementsByTagName('name')->item(0)->textContent;

    $recovery = array();
    if (isset($modification)) {
        $recovery = $modification;
    }

    $files = $dom->getElementsByTagName('modification')->item(0)->getElementsByTagName('file');

    foreach ($files as $file) {
        $operations = $file->getElementsByTagName('operation');
        $files = explode('|', $file->getAttribute('path'));

        foreach ($files as $file) {
            $path = '';
            if ((substr($file, 0, 7) == 'catalog')) {
                $path = DIR_CATALOG . substr($file, 8);
            }
            if ((substr($file, 0, 5) == 'admin')) {
                $path = DIR_APPLICATION . substr($file, 6);
            }
            if ((substr($file, 0, 6) == 'system')) {
                $path = DIR_SYSTEM . substr($file, 7);
            }

            if ($path) {
                $files = glob($path, GLOB_BRACE);

                if ($files) {
                    foreach ($files as $file) {
                        if (substr($file, 0, strlen(DIR_CATALOG)) == DIR_CATALOG) {
                            $key = 'catalog/' . substr($file, strlen(DIR_CATALOG));
                        }
                        if (substr($file, 0, strlen(DIR_APPLICATION)) == DIR_APPLICATION) {
                            $key = 'admin/' . substr($file, strlen(DIR_APPLICATION));
                        }
                        if (substr($file, 0, strlen(DIR_SYSTEM)) == DIR_SYSTEM) {
                            $key = 'system/' . substr($file, strlen(DIR_SYSTEM));
                        }

                        if (!isset($modification[$key])) {
                            $content = file_get_contents($file);
                            $modification[$key] = preg_replace('~\r?\n~', "\n", $content);
                            $original[$key] = preg_replace('~\r?\n~', "\n", $content);
                            $log[] = PHP_EOL . 'FILE: ' . $key;
                        }

                        foreach ($operations as $operation) {
                            $error = $operation->getAttribute('error');

                            $ignoreif = $operation->getElementsByTagName('ignoreif')->item(0);
                            if ($ignoreif) {
                                if ($ignoreif->getAttribute('regex') != 'true') {
                                    if (strpos($modification[$key], $ignoreif->textContent) !== false) {
                                        continue;
                                    }
                                } else {
                                    if (preg_match($ignoreif->textContent, $modification[$key])) {
                                        continue;
                                    }
                                }
                            }

                            $status = false;

                            if ($operation->getElementsByTagName('search')->item(0)->getAttribute('regex') != 'true') {
                                $search = $operation->getElementsByTagName('search')->item(0)->textContent;
                                $trim = $operation->getElementsByTagName('search')->item(0)->getAttribute('trim');
                                $index = $operation->getElementsByTagName('search')->item(0)->getAttribute('index');
                                if (!$trim || $trim == 'true') {
                                    $search = trim($search);
                                }

                                $add = $operation->getElementsByTagName('add')->item(0)->textContent;
                                $trim = $operation->getElementsByTagName('add')->item(0)->getAttribute('trim');
                                $position = $operation->getElementsByTagName('add')->item(0)->getAttribute('position');
                                $offset = $operation->getElementsByTagName('add')->item(0)->getAttribute('offset');
                                if ($offset == '') {
                                    $offset = 0;
                                }
                                if ($trim == 'true') {
                                    $add = trim($add);
                                }

                                $log[] = 'CODE: ' . $search;

                                if ($index !== '') {
                                    $indexes = explode(',', $index);
                                } else {
                                    $indexes = array();
                                }

                                $i = 0;
                                $lines = explode("\n", $modification[$key]);

                                for ($line_id = 0; $line_id < count($lines); $line_id++) {
                                    $line = $lines[$line_id];
                                    $match = false;

                                    if (stripos($line, $search) !== false) {
                                        if (!$indexes) {
                                            $match = true;
                                        } elseif (in_array($i, $indexes)) {
                                            $match = true;
                                        }
                                        $i++;
                                    }

                                    if ($match) {
                                        switch ($position) {
                                            default:
                                            case 'replace':
                                                $new_lines = explode("\n", $add);
                                                if ($offset < 0) {
                                                    array_splice($lines, $line_id + $offset, abs($offset) + 1, array(str_replace($search, $add, $line)));
                                                    $line_id -= $offset;
                                                } else {
                                                    array_splice($lines, $line_id, $offset + 1, array(str_replace($search, $add, $line)));
                                                }
                                                break;
                                            case 'before':
                                                $new_lines = explode("\n", $add);
                                                array_splice($lines, $line_id - $offset, 0, $new_lines);
                                                $line_id += count($new_lines);
                                                break;
                                            case 'after':
                                                $new_lines = explode("\n", $add);
                                                array_splice($lines, ($line_id + 1) + $offset, 0, $new_lines);
                                                $line_id += count($new_lines);
                                                break;
                                        }

                                        $log[] = 'LINE: ' . $line_id;
                                        $status = true;
                                    }
                                }

                                $modification[$key] = implode("\n", $lines);
                            } else {
                                $search = trim($operation->getElementsByTagName('search')->item(0)->textContent);
                                $limit = $operation->getElementsByTagName('search')->item(0)->getAttribute('limit');
                                $replace = trim($operation->getElementsByTagName('add')->item(0)->textContent);
                                if (!$limit) {
                                    $limit = -1;
                                }

                                $match = array();
                                preg_match_all($search, $modification[$key], $match, PREG_OFFSET_CAPTURE);
                                if ($limit > 0) {
                                    $match[0] = array_slice($match[0], 0, $limit);
                                }
                                if ($match[0]) {
                                    $log[] = 'REGEX: ' . $search;
                                    for ($i = 0; $i < count($match[0]); $i++) {
                                        $log[] = 'LINE: ' . (substr_count(substr($modification[$key], 0, $match[0][$i][1]), "\n") + 1);
                                    }
                                    $status = true;
                                }

                                $modification[$key] = preg_replace($search, $replace, $modification[$key], $limit);
                            }

                            if (!$status) {
                                if ($error == 'abort') {
                                    $modification = $recovery;
                                    $log[] = 'NOT FOUND - ABORTING!';
                                    break 5;
                                } elseif ($error == 'skip') {
                                    $log[] = 'NOT FOUND - OPERATION SKIPPED!';
                                    continue;
                                } else {
                                    $log[] = 'NOT FOUND - OPERATIONS ABORTED!';
                                    break;
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    $log[] = '----------------------------------------------------------------';
}

$written = 0;
foreach ($modification as $key => $value) {
    if ($original[$key] != $value) {
        $dir = $out . dirname($key);
        if (!is_dir($dir)) {
            mkdir($dir, 0777, true);
        }
        file_put_contents($out . $key, $value);
        $written++;
    }
}
file_put_contents($out . 'ocmod_replica.log', implode("\n", $log));
echo "written $written files into $out (log: ocmod_replica.log)\n";
