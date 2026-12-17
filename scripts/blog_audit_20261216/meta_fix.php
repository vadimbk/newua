<?php
// SEO meta for categories and ocfilter landing pages:
//  1) apply the "11.11" sheet (TSV: path, h1_ru, title_ru, key_ru, h1_uk, title_uk, key_uk), errors already fixed in the TSV;
//     ocfilter pages get title (H1) + meta; categories get meta and, where the sheet H1 differs, the name;
//     a single-parameter path without a landing page gets a new oc_ocfilter_page; paths with two filter parameters are skipped
//     (the module cannot serve them, see page 398);
//  2) normalise every page that carries the agency template ("30 000 ...") : one correct description tail per language,
//     trimmed titles, no double spaces, plain hyphens, default_meta=1 so the meta is shown.
// Usage: lsphp74 meta_fix.php <config.php> <sheet.tsv> [--apply]
require __DIR__ . '/lib.php';
[$_, $cfg, $sheet] = $argv; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg);
const TAIL = [2 => ' ✓ Ассортимент более 30 000 радиотехнических товаров ✓ 20 лет опыта ✓ Доставка 1-3 дня ⭐ Переходите!',
              3 => ' ✓ Асортимент понад 30 000 радіотехнічних товарів ✓ 20 років досвіду ✓ Доставка 1-3 дні ⭐ Переходьте!'];
$enc = fn($s) => htmlspecialchars($s, ENT_COMPAT, 'UTF-8');
$dec = fn($s) => html_entity_decode($s, ENT_QUOTES, 'UTF-8');
$clean = function ($s) {
  $s = strtr($s, ["\u{2013}" => '-', "\u{2014}" => '-', "\u{00A0}" => ' ', "\u{0420}roskit" => 'Proskit', 'Зйомник' => 'Знімач']);
  return trim(preg_replace('~ {2,}~u', ' ', $s));
};
$cat = []; $r = $db->query("select keyword, substring(query,13) from oc_seo_url where query like 'category_id=%'"); while ($x = $r->fetch_row()) $cat[mb_strtolower($x[0])] = (int)$x[1];

$ops = []; $log = [];
// 1. sheet
foreach (file($sheet) as $line) {
  $c = explode("\t", rtrim($line, "\n")); if (count($c) < 7) continue;
  [$path, $h1[2], $mt[2], $key[2], $h1[3], $mt[3], $key[3]] = $c;
  if ($path === '-') { $log[] = "skip (no page in the sheet, no filter value): {$h1[2]}"; continue; }
  $segs = array_values(array_filter(explode('/', $path), 'strlen'));
  $cid = 0; $i = 0; while ($i < count($segs) && isset($cat[mb_strtolower($segs[$i])])) { $cid = $cat[mb_strtolower($segs[$i])]; $i++; }
  $params = implode('/', array_slice($segs, $i));
  if (!$cid) { $log[] = "skip (no category): $path"; continue; }
  if ($params === '') { $ops[] = ['cat', $cid, $h1, $mt, $key, $path]; continue; }
  $pid = $db->query("select ocfilter_page_id, status from oc_ocfilter_page where category_id=$cid and params='" . $db->real_escape_string($params) . "'")->fetch_row();
  if ($pid && (int)$pid[1] === 0) { $log[] = "skip (landing page $pid[0] disabled): $path"; continue; }
  if (!$pid && substr_count($params, '/') > 1) { $log[] = "skip (two filter parameters, module cannot serve a landing page): $path"; continue; }
  if (!$pid && !preg_match('~^[a-z0-9\-]+(/[a-z0-9\-]+)?$~', $params)) { $log[] = "skip (unexpected params): $path"; continue; }
  if (!$pid && substr_count($params, '/') === 1 && !preg_match('~^(tip|tipy|tip-instrumenta)/~', $params)) { $log[] = "skip (two parameters): $path"; continue; }
  $ops[] = ['ocf', $pid ? (int)$pid[0] : 0, $h1, $mt, $key, $path, $cid, $params];
}
$st = ['cat_meta' => 0, 'cat_renamed' => 0, 'ocf_updated' => 0, 'ocf_created' => 0, 'template_rows' => 0];
if ($apply) $db->begin_transaction();
try {
  foreach ($ops as $o) {
    [$type, $id, $h1, $mt, $key, $path] = $o;
    if ($type === 'ocf' && $id === 0) {
      $log[] = "create landing page: $path";
      if ($apply) {
        $s = $db->prepare("insert into oc_ocfilter_page (category_id, keyword, video, params, `over`, status) values (?, '', '', ?, 'category', 1)");
        $s->bind_param('is', $o[6], $o[7]); $s->execute(); $id = $db->insert_id;
        foreach ([2, 3] as $l) { $s = $db->prepare("insert into oc_ocfilter_page_description (ocfilter_page_id, language_id, meta_title, meta_keyword, meta_description, description, title, default_meta) values (?, ?, '', '', '', '', '', 1)"); $s->bind_param('ii', $id, $l); $s->execute(); }
      }
      $st['ocf_created']++;
    }
    foreach ([2, 3] as $l) {
      $desc = $clean($key[$l]) . TAIL[$l];
      if ($type === 'cat') {
        $cur = $dec($db->query("select name from oc_category_description where category_id=$id and language_id=$l")->fetch_row()[0]);
        if ($cur !== $clean($h1[$l])) { $log[] = "rename category $id/$l: [$cur] -> [{$clean($h1[$l])}]"; $st['cat_renamed']++; }
        if ($apply) { $s = $db->prepare("update oc_category_description set name=?, meta_title=?, meta_description=?, default_meta=1 where category_id=? and language_id=?");
          $a = $enc($clean($h1[$l])); $b = $enc($clean($mt[$l])); $d = $enc($desc); $s->bind_param('sssii', $a, $b, $d, $id, $l); $s->execute(); }
        $st['cat_meta']++;
      } else {
        if ($apply && $id) { $s = $db->prepare("update oc_ocfilter_page_description set title=?, meta_title=?, meta_description=?, default_meta=1 where ocfilter_page_id=? and language_id=?");
          $a = $enc($clean($h1[$l])); $b = $enc($clean($mt[$l])); $d = $enc($desc); $s->bind_param('sssii', $a, $b, $d, $id, $l); $s->execute(); }
        $st['ocf_updated']++;
      }
    }
  }
  // 2. template normalisation on every page that carries it
  $tpl = "(meta_description like '%30 000 радіотехнічних%' or meta_description like '%30 000 радиотехнических%')";
  foreach ([['oc_category_description', 'category_id', 'name'], ['oc_ocfilter_page_description', 'ocfilter_page_id', 'title']] as [$t, $pk, $h]) {
    $r = $db->query("select $pk id, language_id l, $h h, meta_title mt, meta_description md, default_meta dm from $t where $tpl");
    while ($x = $r->fetch_assoc()) {
      $md = $dec($x['md']);
      if (!preg_match('~^(.*?)\s*✓\s*(Ассортимент|Асортимент)~u', $md, $m)) { $log[] = "template not parsed: $t {$x['id']}/{$x['l']}"; continue; }
      $newMd = $clean($m[1]) . TAIL[(int)$x['l']];
      $newMt = $clean($dec($x['mt'])); $newH = $clean($dec($x['h']));
      if ($newMd === $md && $newMt === $dec($x['mt']) && $newH === $dec($x['h']) && (int)$x['dm'] === 1) continue;
      $st['template_rows']++;
      if ((int)$x['dm'] === 0) $log[] = "default_meta 0 -> 1: $t {$x['id']}/{$x['l']}";
      if ($apply) { $s = $db->prepare("update $t set $h=?, meta_title=?, meta_description=?, default_meta=1 where $pk=? and language_id=?");
        $a = $enc($newH); $b = $enc($newMt); $d = $enc($newMd); $s->bind_param('sssii', $a, $b, $d, $x['id'], $x['l']); $s->execute(); }
    }
  }
  if ($apply) $db->commit();
} catch (Throwable $e) { if ($apply) $db->rollback(); echo "ROLLBACK: ", $e->getMessage(), "\n"; exit(1); }
echo $apply ? "APPLIED\n" : "DRY RUN\n"; print_r($st); echo implode("\n", $log), "\n";
