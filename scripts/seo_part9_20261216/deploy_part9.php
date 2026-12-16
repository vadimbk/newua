<?php
// SEO part 9 deploy: category texts + meta, UK rename/keyword of category 104, new blog article, UK keyword for article 182,
// images, .htaccess 301. Usage: lsphp74 deploy_part9.php <config.php> <build.json> <images_base_dir> [--apply]
[$_, $cfg, $buildFile, $imgBase] = $argv; $apply = in_array('--apply', $argv, true);
require $cfg;
$B = json_decode(file_get_contents($buildFile), true);
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$esc = fn($s) => htmlspecialchars($s, ENT_COMPAT, 'UTF-8');
$one = fn($sql) => ($r = $db->query($sql)) ? $r->fetch_row() : null;
echo "DB: ", DB_DATABASE, " | image dir: ", DIR_IMAGE, $apply ? " | APPLY\n" : " | DRY RUN\n";
$problems = [];

// Pre-checks
foreach ($B['categories'] as $c) foreach ([2, 3] as $l) {
  if (!$one("select 1 from oc_category_description where category_id={$c['category_id']} and language_id=$l")) $problems[] = "missing category row {$c['category_id']}/$l";
}
foreach ($B['article']['keyword'] as $l => $kw) if ($one("select 1 from oc_seo_url where keyword='" . $db->real_escape_string($kw) . "'")) $problems[] = "keyword exists: $kw";
foreach ($B['categories'] as $c) if ($c['uk_keyword']) {
  $k = $c['uk_keyword'];
  if (!$one("select 1 from oc_seo_url where query='category_id={$c['category_id']}' and language_id=3 and keyword='{$k['old']}'")) $problems[] = "uk keyword {$k['old']} not found for {$c['category_id']}";
  if ($one("select 1 from oc_seo_url where keyword='{$k['new']}'")) $problems[] = "keyword exists: {$k['new']}";
}
foreach ($B['blog_uk_keyword'] as $b) {
  if ($one("select 1 from oc_seo_url where query='blogarticle_id={$b['blogarticle_id']}' and language_id=3")) echo "note: article {$b['blogarticle_id']} already has uk keyword, skip\n";
  elseif ($one("select 1 from oc_seo_url where keyword='{$b['keyword']}'")) $problems[] = "keyword exists: {$b['keyword']}";
}
$cat9 = $one("select 1 from oc_oct_blogcategory where blogcategory_id=" . (int)$B['article']['blogcategory_id']);
if (!$cat9) $problems[] = "blog category {$B['article']['blogcategory_id']} missing";
foreach ($B['images'] as [$src, $dst]) if (!is_file("$imgBase/$src")) $problems[] = "image source missing: $src";
$ht = dirname(rtrim(DIR_IMAGE, '/')) . '/.htaccess';
$htText = file_get_contents($ht);
$htHas = strpos($htText, $B['htaccess_redirect']) !== false;
if ($problems) { echo "PROBLEMS:\n - ", implode("\n - ", $problems), "\n"; exit(1); }

// Report plan
foreach ($B['categories'] as $c) foreach ([2, 3] as $l) {
  $old = $one("select length(description), meta_title, default_meta, name from oc_category_description where category_id={$c['category_id']} and language_id=$l");
  printf("category %d/%d: description %d -> %d bytes, default_meta %s -> 1%s\n", $c['category_id'], $l, $old[0], strlen($esc($c['lang'][$l]['html'])), $old[2],
    isset($c['rename'][$l]) ? " | rename: {$old[3]} -> {$c['rename'][$l]}" : '');
}
echo "article: new, keywords ", implode(' / ', $B['article']['keyword']), ", blog category ", $B['article']['blogcategory_id'], "\n";
echo "images: ", count($B['images']), " files; htaccess redirect ", $htHas ? "already present" : "to add", "\n";
if (!$apply) exit(0);

// Images (never overwrite)
foreach ($B['images'] as [$src, $dst]) {
  $to = DIR_IMAGE . $dst;
  if (!is_dir(dirname($to))) mkdir(dirname($to), 0775, true);
  if (!is_file($to)) { copy("$imgBase/$src", $to); echo "image $dst\n"; } else echo "image exists $dst\n";
}

$db->begin_transaction();
try {
  foreach ($B['categories'] as $c) {
    $id = (int)$c['category_id'];
    foreach ([2, 3] as $l) {
      $v = $c['lang'][$l];
      $st = $db->prepare("update oc_category_description set description=?, meta_title=?, meta_description=?, default_meta=1 where category_id=? and language_id=?");
      $d = $esc($v['html']); $mt = $esc($v['meta_title']); $md = $esc($v['meta_description']);
      $st->bind_param('sssii', $d, $mt, $md, $id, $l); $st->execute();
      if (isset($c['rename'][$l])) {
        $n = $esc($c['rename'][$l]);
        $st = $db->prepare("update oc_category_description set name=? where category_id=? and language_id=?"); $st->bind_param('sii', $n, $id, $l); $st->execute();
      }
    }
    if ($c['uk_keyword']) {
      $st = $db->prepare("update oc_seo_url set keyword=? where query=? and language_id=3 and keyword=?");
      $q = "category_id=$id"; $st->bind_param('sss', $c['uk_keyword']['new'], $q, $c['uk_keyword']['old']); $st->execute();
      if ($st->affected_rows !== 1) throw new RuntimeException("uk keyword update failed for $id");
    }
  }
  $A = $B['article'];
  // Dates from the DB clock (PHP runs in EET, MariaDB in UTC; the blog shows only date_available <= NOW()).
  $st = $db->prepare("insert into oc_oct_blogarticle (image, sort_order, status, viewed, blogauthor_id, date_available, date_added, date_modified) values (?, 1, 1, 0, 0, date(now()), date(now()), now())");
  $st->bind_param('s', $A['cover']); $st->execute();
  $aid = $db->insert_id; echo "article id $aid\n";
  foreach ([2, 3] as $l) {
    $v = $A['lang'][$l];
    $st = $db->prepare("insert into oc_oct_blogarticle_description (blogarticle_id, language_id, name, shot_description, description, products_title, tag, meta_title, meta_description, meta_keyword) values (?, ?, ?, ?, ?, '', '', ?, ?, '')");
    $n = $esc($v['name']); $s = $esc($v['shot']); $d = $esc($v['html']); $mt = $esc($v['meta_title']); $md = $esc($v['meta_description']);
    $st->bind_param('iisssss', $aid, $l, $n, $s, $d, $mt, $md); $st->execute();
    $st = $db->prepare("insert into oc_seo_url (store_id, language_id, query, keyword) values (0, ?, ?, ?)");
    $q = "blogarticle_id=$aid"; $st->bind_param('iss', $l, $q, $A['keyword'][$l]); $st->execute();
  }
  $db->query("insert into oc_oct_blogarticle_to_store (blogarticle_id, store_id) values ($aid, 0)");
  $db->query("insert into oc_oct_blogarticle_to_layout (blogarticle_id, store_id, layout_id) values ($aid, 0, 0)");
  $db->query("insert into oc_oct_blogarticle_to_author (blogauthor_id, blogarticle_id) values (0, $aid)");
  $db->query("insert into oc_oct_blogarticle_to_category (blogarticle_id, blogcategory_id) values ($aid, " . (int)$A['blogcategory_id'] . ")");
  foreach ($B['blog_uk_keyword'] as $b) {
    if ($one("select 1 from oc_seo_url where query='blogarticle_id={$b['blogarticle_id']}' and language_id=3")) continue;
    $st = $db->prepare("insert into oc_seo_url (store_id, language_id, query, keyword) values (0, 3, ?, ?)");
    $q = "blogarticle_id={$b['blogarticle_id']}"; $st->bind_param('ss', $q, $b['keyword']); $st->execute();
  }
  $db->commit(); echo "COMMIT\n";
  file_put_contents(__DIR__ . '/deploy_part9_article_id_' . DB_DATABASE . '.txt', $aid . "\n");
} catch (Throwable $e) { $db->rollback(); echo "ROLLBACK: ", $e->getMessage(), "\n"; exit(1); }

if (!$htHas) {
  $marker = "# SEO part 9 (2026-12-16): uk category 104 keyword changed\n" . $B['htaccess_redirect'] . "\n";
  $pos = strpos($htText, "Redirect 301 /uk/");
  $new = $pos === false ? $htText . "\n" . $marker : substr($htText, 0, $pos) . $marker . substr($htText, $pos);
  file_put_contents($ht, $new); echo "htaccess updated\n";
}
