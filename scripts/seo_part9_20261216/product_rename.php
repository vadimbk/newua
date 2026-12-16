<?php
// Rename one product (name per language) and insert the model into meta_title/meta_description.
// Values come from a JSON file. Usage: lsphp74 product_rename.php <config.php> <values.json> [--apply]
$cfg = $argv[1]; $v = json_decode(file_get_contents($argv[2]), true); $apply = in_array('--apply', $argv, true);
require $cfg;
$db = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, DB_PORT); $db->set_charset('utf8mb4');
$pid = (int)$v['product_id'];
echo "DB: ", DB_DATABASE, $apply ? " APPLY\n" : " DRY RUN\n";
$undo = [];
if ($apply) $db->begin_transaction();
$r = $db->query("select language_id, name, meta_title, meta_description from oc_product_description where product_id=$pid");
while ($row = $r->fetch_assoc()) {
  $lid = $row['language_id'];
  if (!isset($v['name'][$lid])) continue;
  $name = htmlspecialchars($v['name'][$lid], ENT_QUOTES, 'UTF-8');
  $mt = str_replace($v['find'], $v['replace'], $row['meta_title']);
  $md = str_replace($v['find'], $v['replace'], $row['meta_description']);
  echo "lang $lid\n  name: {$row['name']} -> $name\n  meta_title: $mt\n";
  $undo[] = sprintf("update oc_product_description set name='%s', meta_title='%s', meta_description='%s' where product_id=%d and language_id=%d;",
    $db->real_escape_string($row['name']), $db->real_escape_string($row['meta_title']), $db->real_escape_string($row['meta_description']), $pid, $lid);
  if ($apply) {
    $st = $db->prepare("update oc_product_description set name=?, meta_title=?, meta_description=? where product_id=? and language_id=?");
    $st->bind_param('sssii', $name, $mt, $md, $pid, $lid); $st->execute();
    echo "  updated: ", $st->affected_rows, "\n";
  }
}
if ($apply) { $db->commit(); file_put_contents(__DIR__ . '/product_rename_undo_' . DB_DATABASE . '.sql', implode("\n", $undo) . "\n"); }
