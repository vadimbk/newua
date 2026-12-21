<?php
/* DB part of the list: dictionaries, alert letters, Simple and LiqPay settings, one banner.
   usage: apply_db.php <config.php> <backup.json> [--apply]   Ukrainian (language_id 3) only. */
require $argv[1]; $bak = $argv[2]; $apply = in_array('--apply', $argv);
$d = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $d->set_charset('utf8'); $p = DB_PREFIX;
mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
$log = array(); $bad = 0;
$put = function ($t, $col, $pk, $new) use ($d, $p, &$log, &$bad) {
  $w = array(); foreach ($pk as $k => $v) $w[] = "`$k`='" . $d->real_escape_string($v) . "'"; $w = implode(' AND ', $w);
  $r = $d->query("SELECT `$col` v FROM `$p$t` WHERE $w"); if ($r->num_rows != 1) { echo "ROWS {$r->num_rows} $t $w\n"; $bad++; return; }
  $old = $r->fetch_assoc()['v']; $n = is_callable($new) ? $new($old) : $new[1];
  if ($old === $n) return;
  if (!is_callable($new) && trim($old) !== $new[0]) { echo "DIFFERENT $t.$col $w: $old\n"; $bad++; return; }
  $log[] = array('t' => $p . $t, 'col' => $col, 'where' => $w, 'old' => $old, 'new' => $n);
};
$dict = array(
 'stock_status' => array(5 => array('Немає в наявності', 'Немає в продажу'), 6 => array('2-3 Дні', 'Очікується за 2-3 дні'), 7 => array('Присутній на складі', 'Є на складі'), 8 => array('Під замовлення', 'На замовлення'), 9 => array('Уточнюйте', 'Уточнюйте в менеджера'), 10 => array('Знятий з виробництва', 'Знято з виробництва'), 11 => array('Під замовлення 7-21 день', 'На замовлення, 7-21 день')),
 'order_status' => array(7 => array('Очікуюче', 'Очікує'), 10 => array('Невдало', 'Не вдалося'), 14 => array('Вийшов термін', 'Строк минув'), 19 => array('Відміна замовлення', 'Замовлення скасовано'), 20 => array('Очікування Розстрочка', 'Очікується розстрочка'), 21 => array('Платіж відхилений', 'Платіж відхилено'), 22 => array('Платеж отменен', 'Платіж скасовано'), 25 => array('Помилка для створення платежу', 'Помилка створення платежу')),
 'return_reason' => array(1 => array('Dead On Arrival', 'Товар не працює з моменту отримання'), 2 => array('Received Wrong Item', 'Надіслали не той товар'), 3 => array('Order Error', 'Помилка в замовленні'), 4 => array('Faulty, please supply details', 'Товар несправний (опишіть)'), 5 => array('Other, please supply details', 'Інше (опишіть)')),
 'return_action' => array(1 => array('Refunded', 'Кошти повернено'), 2 => array('Credit Issued', 'Зараховано на баланс'), 3 => array('Replacement Sent', 'Надіслано заміну')),
 'return_status' => array(1 => array('Pending', 'Очікує'), 2 => array('Awaiting Products', 'Чекаємо на товар'), 3 => array('Complete', 'Завершено')));
foreach ($dict as $t => $rows) foreach ($rows as $id => $v) $put($t, 'name', array($t . '_id' => $id, 'language_id' => 3), $v);
foreach (array('weight' => array(1 => array('Kilogram', 'Кілограм', 'kg', 'кг'), 2 => array('Gram', 'Грам', 'g', 'г')), 'length' => array(1 => array('Centimeter', 'Сантиметр', 'cm', 'см'), 2 => array('Millimeter', 'Міліметр', 'mm', 'мм'), 3 => array('Inch', 'Дюйм', 'in', 'дюйм'))) as $c => $rows)
 foreach ($rows as $id => $v) { $k = array($c . '_class_id' => $id, 'language_id' => 3); $put($c . '_class_description', 'title', $k, array($v[0], $v[1])); $put($c . '_class_description', 'unit', $k, array($v[2], $v[3])); }
foreach ($d->query("SELECT banner_image_id i FROM `{$p}banner_image` WHERE language_id=3 AND title='Інтертори для безперебійної роботи'")->fetch_all() as $b) $put('banner_image', 'title', array('banner_image_id' => $b[0]), array('Інтертори для безперебійної роботи', 'Інвертори для безперебійної роботи'));
foreach (array(1, 2, 3) as $id) $put('ocdw_in_stock_alert_field_description', 'error_text', array('field_id' => $id, 'language_id' => 3), array('Це поле не повинно бути порожнім!', 'Заповніть це поле!'));
$rep = function ($m) { return function ($s) use ($m) { return strtr($s, $m); }; };
foreach (array(1, 2, 3, 4, 5, 6) as $id) { $k = array('template_id' => $id, 'language_id' => 3);
 $put('ocdw_in_stock_alert_email_template_description', 'subject', $k, $rep(array('Повідомлення про наявність товару' => 'Заявка на повідомлення про товар', "Товар з'явився в наяності" => 'Товар знову в продажу')));
 $put('ocdw_in_stock_alert_email_template_description', 'template', $k, $rep(array('Запросили повідомлення про появу товару у наявності:' => "Просять повідомити, коли товар з'явиться в продажу:", 'Ви запросили про появу товару у наявності:' => "Ви просили повідомити, коли товар з'явиться в продажу:", "товар, який Вас зацікавив, з'явився в наявності:" => 'товар, який вас зацікавив, знову в продажу:'))); }
foreach (array('payment_liqpayplus_allmet_instruction_3', 'payment_liqpayplus_allmet_mail_instruction_3') as $k) $put('setting', 'value', array('store_id' => 0, 'key' => $k), $rep(array('Ваша оплата за замовленням зарезервована до підтвердження по наявності продукції' => 'Кошти за замовлення зарезервовано, доки ми не підтвердимо, що товар є')));
$sm = array('Наложений платіж' => 'Післяплата', 'згідно з діючими у неї тарифами' => 'за своїми тарифами', 'заощадити від 1,5% від суми' => 'заощадити від 1,5% суми', 'Безготівкова за рахунком З ПДВ' => 'Безготівкова оплата за рахунком із ПДВ', 'Безготівкова за рахунком БЕЗ ПДВ' => 'Безготівкова оплата за рахунком без ПДВ', 'Передплата на розрахунковий рахунок ПриватБанку' => 'Передплата на рахунок у ПриватБанку', 'Самовивіз в Києві' => 'Самовивіз у Києві', 'Відправка службою Нова Пошта' => 'Доставка у відділення Нової пошти', 'Замовлення буде доставлений Вам вже на наступний день' => 'Замовлення надійде вже наступного дня', 'При оформленні замовлення до 12-00 можлива доставка в той же день' => 'Якщо оформити замовлення до 12:00, можлива доставка того самого дня', 'Підтвердіть пароль' => 'Підтвердьте пароль', 'Хочу отримувати інформацію про гарячі пропозиції і знижки першим!' => 'Хочу першим дізнаватися про акції та знижки!', 'Вам передзвонити?' => 'Зателефонувати вам?');
$put('setting', 'value', array('store_id' => 0, 'key' => 'simple_settings'), function ($s) use ($sm, &$bad) {
  $o = json_decode($s); $flags = strpos($s, '\\u04') === false ? JSON_UNESCAPED_UNICODE : 0; if (strpos($s, '\\/') === false) $flags |= JSON_UNESCAPED_SLASHES;
  if (json_encode($o, $flags) !== $s) { echo "simple_settings: JSON does not round-trip\n"; $bad++; return $s; }
  $hit = array(); $walk = function (&$x, $uk) use (&$walk, $sm, &$hit) { if (is_object($x) || is_array($x)) { foreach ($x as $k => &$v) $walk($v, $uk || $k === 'uk_ua'); }
    elseif ($uk && is_string($x)) foreach ($sm as $a => $b) if (strpos($x, $a) !== false) { $x = str_replace($a, $b, $x); $hit[$a] = 1; } };
  $walk($o, false); foreach ($sm as $a => $b) if (!isset($hit[$a]) && strpos(json_encode($o, 256), $b) === false) { echo "simple_settings: not found: $a\n"; $bad++; }
  return json_encode($o, $flags); });
echo DB_DATABASE, ': to change ', count($log), ", problems $bad\n"; if ($bad) exit(1);
if ($apply && $log) { if (is_file($bak)) die("backup exists\n"); file_put_contents($bak, json_encode($log, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
  $d->begin_transaction(); foreach ($log as $l) { $d->query("UPDATE `$l[t]` SET `$l[col]`='" . $d->real_escape_string($l['new']) . "' WHERE $l[where]"); if ($d->affected_rows != 1) { $d->rollback(); die("affected {$d->affected_rows} $l[where]\n"); } } $d->commit(); echo "APPLIED\n"; }
