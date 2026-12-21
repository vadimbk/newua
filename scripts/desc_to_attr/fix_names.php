<?php
/**
 * Replace product names (name, meta_title, name repeated in the description) from a reviewed TSV, one DB. lsphp74.
 *   php fix_names.php --config=<config.php> --ops=<tsv> --save=<dir> [--apply]
 * TSV: pid lang field old new. Every live value must equal old, otherwise nothing is written.
 * Field description: old is a fragment that must occur exactly once in the stored text; only it is replaced.
 * Backup: <dir>/names_backup_<ts>.json (same columns, old values) - swap old/new to roll back.
 */
$o = getopt('', array('config:', 'ops:', 'save:', 'apply'));
require $o['config'];
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE); $m->set_charset('utf8mb4');
$t = DB_PREFIX . 'product_description';
$ops = array();
foreach (array_slice(file($o['ops'], FILE_IGNORE_NEW_LINES), 1) as $x) if (trim($x) !== '') $ops[] = explode("\t", $x);
$get = function ($pid, $l, $f) use ($m, $t) {
    if (!in_array($f, array('name', 'meta_title', 'description'), true)) throw new RuntimeException("field $f");
    $r = $m->query("SELECT `$f` FROM `$t` WHERE product_id=" . (int)$pid . " AND language_id=" . (int)$l)->fetch_row();
    return $r ? $r[0] : null;
};
echo 'DB ', DB_DATABASE, "\n"; $bad = 0;
foreach ($ops as &$y) if ($y[2] === 'description') { // expand the fragment to the whole text
    $v = (string)$get($y[0], $y[1], $y[2]);
    if (substr_count($v, $y[3]) !== 1) { echo "DIFF $y[0]/$y[1]: fragment found ", substr_count($v, $y[3]), " times\n"; exit(1); }
    $y[4] = str_replace($y[3], $y[4], $v); $y[3] = $v;
}
unset($y);
foreach ($ops as $x) if (($v = $get($x[0], $x[1], $x[2])) !== $x[3]) { echo "DIFF $x[0]/$x[1]/$x[2]: $v\n"; $bad++; }
if ($bad) exit(1);
echo count($ops), " values match\n";
if (!isset($o['apply'])) exit;
if (!is_dir($o['save'])) throw new RuntimeException('no save dir');
$b = $o['save'] . '/names_backup_' . date('Ymd_His') . '.json';
if (!file_put_contents($b, json_encode($ops, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT))) throw new RuntimeException('backup failed');
$m->begin_transaction();
foreach ($ops as $x) {
    $s = $m->prepare("UPDATE `$t` SET `$x[2]`=? WHERE product_id=? AND language_id=? AND `$x[2]`=?");
    $s->bind_param('siis', $x[4], $x[0], $x[1], $x[3]); $s->execute();
    if ($s->affected_rows !== 1) { $m->rollback(); throw new RuntimeException("not written $x[0]/$x[1]/$x[2]"); }
}
$m->commit();
foreach ($ops as $x) echo $get($x[0], $x[1], $x[2]) === $x[4] ? 'ok ' : 'BAD ', "$x[0]/$x[1]/$x[2] ", mb_substr($x[4], 0, 160, 'UTF-8'), "\n";
echo "backup $b\n";
