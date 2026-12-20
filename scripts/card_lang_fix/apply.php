<?php
// Write data/out.json (assemble.py) into oc_product_description: description, name, meta_title, meta_description.
// Guards: wrong-language letters, blog_store round-trip, the current value must equal the value the translation was judged against
// (otherwise the field is reported and skipped), JSON backup of the whole rows, one transaction, affected_rows = 1 per update.
// Usage: lsphp74 apply.php <ls|prod> [--apply] [--ids=file]
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
$site = $argv[1]; $apply = in_array('--apply', $argv, true);
if (!in_array($site, ['ls', 'prod'], true)) { fwrite(STDERR, "site?\n"); exit(1); }
$db = blog_db($site === 'prod' ? '/var/www/radio-shop.com.ua/html/config.php' : '/var/www/ls.radio-shop.com.ua/html/config.php');
$J = json_decode(file_get_contents(__DIR__ . '/data/' . (preg_match('~--file=([\w.]+)~', implode(' ', $argv), $fm) ? $fm[1] : 'out.json')), true); if (!$J) { fwrite(STDERR, "bad json\n"); exit(1); }
$allow = file_exists(__DIR__ . '/allow_letters.txt') ? array_flip(array_filter(array_map('trim', file(__DIR__ . '/allow_letters.txt')))) : [];
// fields written by earlier waves of this script: md5 of the value, so a later wave may replace its own text but never a foreign edit
$wf = __DIR__ . "/data/written_$site.json"; $W = file_exists($wf) ? json_decode(file_get_contents($wf), true) : [];
$bk = []; $up = []; $same = 0; $skip = [];
foreach ($J as $k => $set) {
  [$p, $l] = array_map('intval', explode('/', $k));
  $x = $db->query("select * from oc_product_description where product_id=$p and language_id=$l")->fetch_assoc();
  if (!$x) { $skip[] = "$k missing"; continue; }
  foreach ($set as $f => $v) {
    if (!in_array($f, ['description', 'name', 'meta_title', 'meta_description'], true)) exit("bad field $f\n");
    $plain = $f === 'description' ? html_entity_decode(strip_tags($v['new']), ENT_QUOTES, 'UTF-8') : html_entity_decode($v['new'], ENT_QUOTES, 'UTF-8');
    if ($f !== 'description' && mb_strlen($v['new']) > 255) { $skip[] = "$k $f longer than 255"; continue; }
    if (trim($plain) === '') { $skip[] = "$k $f empty"; continue; }
    if (!isset($allow["$k $f"]) && preg_match($l == 2 ? '/[іїєґ]/ui' : '/[ыэъё]/ui', $plain, $m)) { $skip[] = "$k $f wrong letter {$m[0]}"; continue; }
    $n = $f === 'description' ? blog_store($v['new']) : $v['new'];
    if ($x[$f] === $n) { $same++; $W["$k $f"] = md5($v['new']); continue; }
    $cur = $f === 'description' ? blog_render($x[$f]) : $x[$f];
    if ($cur === $v['new']) { $same++; $W["$k $f"] = md5($v['new']); continue; }
    if ($cur !== $v['old'] && ($W["$k $f"] ?? '') !== md5($cur)) { $skip[] = "$k $f changed since export"; continue; }
    $bk[$k] = $x; $up[] = [$f, $n, $p, $l, $x[$f], $v['new']];
  }
}
echo "$site: to update " . count($up) . ' fields / ' . count($bk) . " rows, already equal $same, skipped " . count($skip) . "\n";
foreach ($skip as $s) echo "  skip $s\n";
file_put_contents($wf, json_encode($W));
if (!$apply || !$up) { echo $apply ? "nothing\n" : "dry-run\n"; exit(0); }
$bf = '/var/www/radio-shop.com.ua/save/card_lang_fix_' . $site . '_before_' . date('Ymd_His') . '_' . getmypid() . '.json';
if (!file_put_contents($bf, json_encode($bk, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT))) { fwrite(STDERR, "backup failed\n"); exit(1); }
echo "backup: $bf\n";
$db->begin_transaction();
foreach ($up as [$f, $n, $p, $l, $o, $nv]) {
  $st = $db->prepare("update oc_product_description set $f=? where product_id=? and language_id=? and binary $f=binary ?");
  $st->bind_param('siis', $n, $p, $l, $o); $st->execute();
  if ($st->affected_rows !== 1) { $db->rollback(); fwrite(STDERR, "$p/$l $f affected {$st->affected_rows} {$st->error}, rolled back\n"); exit(1); }
}
$db->commit(); foreach ($up as $u) $W["$u[2]/$u[3] $u[0]"] = md5($u[5]); file_put_contents($wf, json_encode($W)); echo "written\n";
