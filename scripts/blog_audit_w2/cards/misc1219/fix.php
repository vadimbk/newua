<?php
// fix.php <config.php> <backup_dir> [--apply] - product cards, 2026-12-19 (backlog rows of articles 253/185, owner: "карточки делай"):
// KEMOT 230/115 V converters 7793628/29/30: "Инвертор" in meta titles -> "Преобразователь напряжения 230/115 В", 230/115 В added to
//   names, the Polish "из США в Польше / польских устройств" sentence rewritten for Ukraine. Category 206 (slug preobrazovateli-napryazheniya) kept.
// KEMOT SER-1000 7793618: "напряжение в Польше" sentence rewritten; "230 В +-3%" -> +-5% (the card's own spec says +-5%; +-3% is MSER-1000).
// Mean Well RS-25-12 7793265: "защищает LED-лампы от скачков напряжения" -> protections per datasheet (short circuit / overload /
//   over voltage, 300 VAC input surge 5 s; a253/dl/RS-25-SPEC.PDF features block). UK strings via AI Studio (uk_in.txt.out.txt).
require '/var/www/ls.radio-shop.com.ua/scripts/blog_audit_20261216/lib.php';
[$cfg, $bdir] = [$argv[1], $argv[2]]; $apply = in_array('--apply', $argv, true);
$db = blog_db($cfg); $e = fn($s) => htmlspecialchars(str_replace("'", '&#39;', $s), ENT_COMPAT, 'UTF-8');
$R = [];
foreach ([[7793628, '400 Вт/500 ВА'], [7793629, '800 Вт / 1000 ВА'], [7793630, '1600 Вт / 2000 ВА']] as [$id, $p]) {
  $R[] = [$id, 2, 'name', "Преобразователь напряжения KEMOT $p", "Преобразователь напряжения 230/115 В KEMOT $p"];
  $R[] = [$id, 2, 'meta_title', "Инвертор KEMOT $p", "Преобразователь напряжения 230/115 В KEMOT $p"];
  $R[] = [$id, 3, 'name', "Перетворювач напруги KEMOT $p", "Перетворювач напруги 230/115 В KEMOT $p"];
  $R[] = [$id, 3, 'meta_title', "Інвертор KEMOT $p", "Перетворювач напруги 230/115 В KEMOT $p"];
  $R[] = [$id, 2, 'description', $e('Это устройство будет использоваться везде, где мы хотим безопасно использовать иностранное оборудование, например из США в Польше или для питания польских устройств в большинстве европейских стран.'), $e('Это устройство пригодится везде, где нужно безопасно подключить технику на 115 В (например, из США) к сети 230 В или технику на 230 В к сети 115 В.')];
  $R[] = [$id, 3, 'description', $e($id == 7793628 ? 'Цей пристрій буде використовуватися скрізь, де ми хочемо безпечно використовувати іноземне обладнання, наприклад США в Польщі або для живлення польських пристроїв у більшості європейських країн.' : 'Цей пристрій буде використовуватися скрізь, де ми хочемо безпечно використовувати іноземне обладнання, наприклад, США в Польщі або для живлення польських пристроїв у більшості європейських країн.'), $e('Цей пристрій стане в пригоді скрізь, де потрібно безпечно під\'єднати техніку на 115 В (наприклад, зі США) до мережі 230 В або техніку на 230 В до мережі 115 В.')];
}
$R[] = [7793618, 2, 'description', $e('Несмотря на то, что напряжение в Польше составляет 230 В, часто бывают ситуации, когда оно нестабильно.'), $e('Номинальное напряжение бытовой сети - 230 В, но часто бывают ситуации, когда оно нестабильно.')];
$R[] = [7793618, 3, 'description', $e('Незважаючи на те, що напруга в Польщі становить 230 В, часто бувають ситуації, коли вона нестабільна.'), $e('Номінальна напруга побутової мережі - 230 В, але часто трапляються ситуації, коли вона нестабільна.')];
$R[] = [7793618, 2, 'description', $e('Независимо от нагрузки сети и колебаний выходного напряжения стабилизатор KEMOT SER-1000 поддерживает их на уровне 230 В &plusmn;3%, что позволяет эффективно работать всем устройствам, в том числе чувствительным к качеству напряжения сети.'), $e('Независимо от нагрузки сети и колебаний входного напряжения стабилизатор KEMOT SER-1000 поддерживает выходное напряжение на уровне 230 В &plusmn;5%, что позволяет эффективно работать всем устройствам, в том числе чувствительным к качеству напряжения сети.')];
$R[] = [7793618, 3, 'description', $e('Незалежно від навантаження мережі та коливань вихідної напруги стабілізатор KEMOT SER-1000 підтримує їх на рівні 230 &plusmn;3%, що дозволяє ефективно працювати всім пристроям, у тому числі чутливим до якості напруги мережі.'), $e(str_replace('±', '&plusmn;', 'Незалежно від навантаження мережі та коливань вхідної напруги стабілізатор KEMOT SER-1000 підтримує вихідну напругу на рівні 230 В ±5%, що дає змогу ефективно працювати всім пристроям, зокрема чутливим до якості напруги мережі.'))];
$R[] = [7793265, 2, 'description', $e('Блок питания Mean Well RS-25-12 защищает LED-лампы от скачков напряжения, замыкания и перегрузки.'), $e('Блок питания Mean Well RS-25-12 имеет защиту от короткого замыкания, перегрузки и перенапряжения на выходе, а на входе, по данным Mean Well, выдерживает импульс 300 В переменного тока в течение 5 секунд.')];
$R[] = [7793265, 3, 'description', $e('Блок живлення Mean Well RS-25-12 захищає LED-лампи від стрибків напруги, замикання та перевантаження.'), $e('Блок живлення Mean Well RS-25-12 має захист від короткого замикання, перевантаження та перенапруги на виході, а на вході, за даними Mean Well, витримує імпульс 300 В змінного струму протягом 5 секунд.')];
$ids = array_values(array_unique(array_column($R, 0))); $rows = [];
foreach ($ids as $id) foreach ([2, 3] as $l) $rows["$id|$l"] = $db->query("select * from oc_product_description where product_id=$id and language_id=$l")->fetch_assoc();
$bk = $rows; $n = 0;
foreach ($R as [$id, $l, $f, $o, $nw]) { $s = $rows["$id|$l"][$f];
  if ($o !== $nw && strpos($s, $nw) !== false && strpos($s, $o) === false) { echo "$id/$l/$f already\n"; continue; }
  if ($f !== 'description') { if ($s !== $o) exit("$id/$l/$f: unexpected '$s'\n"); $rows["$id|$l"][$f] = $nw; $n++; echo "$id/$l/$f: ok\n"; continue; }
  $c = substr_count($s, $o); if ($c !== 1) exit("$id/$l/$f: count $c for: $o\n");
  $rows["$id|$l"][$f] = str_replace($o, $nw, $s); $n++; echo "$id/$l/$f: ok\n"; }
echo "$n changes\n"; if (!$apply || !$n) { echo $apply ? "nothing\n" : "dry-run\n"; exit(0); }
$b = rtrim($bdir, '/') . '/misc1219_cards_before_' . date('Ymd_His') . '.json'; file_put_contents($b, json_encode($bk, JSON_UNESCAPED_UNICODE)) or exit(1); echo "backup: $b\n";
$st = $db->prepare("update oc_product_description set name=?, description=?, meta_title=? where product_id=? and language_id=?");
foreach ($rows as $k => $r) { [$id, $l] = array_map('intval', explode('|', $k)); $st->bind_param('sssii', $r['name'], $r['description'], $r['meta_title'], $id, $l); $st->execute(); }
echo "written\n";
$root = dirname(dirname($cfg)); $sf = "$root/storage/lscache_autopurge_state.json"; $lk = "$root/storage/lscache_autopurge.lock";
if (is_file($sf)) { $h = fopen($lk, 'c'); flock($h, LOCK_EX); $j = json_decode(file_get_contents($sf), true);
  if (is_array($j)) { foreach ($ids as $id) if (isset($j[$id])) $j[$id] = 'invalidated'; file_put_contents($sf, json_encode($j)); echo "autopurge state invalidated\n"; }
  flock($h, LOCK_UN); fclose($h); } else echo "no autopurge state\n";
