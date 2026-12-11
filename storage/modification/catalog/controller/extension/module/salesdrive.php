<?php

/* OpenCart 2.3, 3.0 */

class ControllerExtensionModuleSalesdrive extends Controller
{
	public function eventAddOrderHistory($route, $event_data) {

		if($this->config->get('module_salesdrive_status') != 1){
			return;
		}
		if(!isset($event_data[0])){
			return;
		}

		$this->load->model('account/order');
		$this->load->model('checkout/order');
		$this->load->model('catalog/product');

			$data['position'] = isset($setting['position']) ? $setting['position'] : '';
			

		$order_id = $event_data[0];

		if (count($this->model_account_order->getOrderHistories($order_id)) > 1) {
			return;
		}

		$this->pushOrder((int)$order_id);
	}

	// Builds the /handler/ payload. On the checkout request the referer and the utm cookies belong to the buyer,
	// that is why pushOrder() stores the payload and every retry resends it unchanged.
	private function buildOrderData($order_id) {
		$this->load->model('account/order');
		$this->load->model('checkout/order');
		$this->load->model('catalog/product');

			$data['position'] = isset($setting['position']) ? $setting['position'] : '';
			

		$order = $this->model_checkout_order->getOrder($order_id);
		if (!$order) {
			return array();
		}
		$order_products = $this->model_account_order->getOrderProducts($order_id);
		$order_totals = $this->model_account_order->getOrderTotals($order_id);
		$order_custom_field = $order['custom_field'];

		$data = array();
		$data['externalId'] = $order_id;
		$data['fName'] = htmlspecialchars_decode($order['firstname']);
		$data['lName'] = htmlspecialchars_decode($order['lastname']);
		$data['phone'] = $order['telephone'];
		$email = $order['email'];
		if(strpos($email,'localhost')!==false){
			$email = '';
		}
		$data['email'] = $email;
		$data['company'] = htmlspecialchars_decode($order['shipping_company']);
		$data['products'] = array();
		
		$product_bind = $this->config->get('module_salesdrive_product_bind') ? $this->config->get('module_salesdrive_product_bind') : 'id';
		
		foreach ($order_products as $product) {
			$options = $this->model_account_order->getOrderOptions($order_id, $product['order_product_id']);
			$product_info = $this->model_catalog_product->getProduct($product['product_id']);

			$product_data = array(
				'id' => $product['product_id'],
				'model' => $product['model'],
				'sku' => $product_info['sku'],
				'name' => htmlspecialchars_decode($product['name']),
			);

			//generate virtual products by options
			$product_data = $this->getVirtualProductData($product_data, $options);

			$description = '';
			if($options){
				foreach($options as $option){
					if($option['product_option_value_id'] === '0'){
						$description .= htmlspecialchars_decode($option['name']).': '.htmlspecialchars_decode($option['value']).";\n";
					}
				}
			}
			$id = $product_data['id'];
			$name = htmlspecialchars_decode($product_data['name']);
			if($product_bind == 'model'){
				if($product_data['model']){
					$id = $product_data['model'];
				}
				else{
					$id = 'НЕ УКАЗАНА МОДЕЛЬ';
					$description .= $name;
					$name = 'НЕ УКАЗАНА МОДЕЛЬ';
				}
			}
			if($product_bind == 'sku'){
				if($product_data['sku']){
					$id = $product_data['sku'];
				}
				else{
					$id = 'НЕ УКАЗАН SKU';
					$description .= $name;
					$name = 'НЕ УКАЗАН SKU';
				}
			}

          if(!empty($result['product_id'])){
            $AvailArray = Array(
                'quantity' => $result['quantity'],
                'stock_status_id' => $result['stock_status_id'],
                'product_id' => $result['product_id'],
                );
            } else if(!empty($product_info['product_id'])){
             $AvailArray = Array(
                'quantity' => $product_info['quantity'],
                'stock_status_id' => $product_info['stock_status_id'],
                'product_id' => $product_info['product_id'],
                );
            } else if(!empty($product['product_id'])){
            $AvailArray = Array(
                'quantity' => $product['quantity'],
                'stock_status_id' => $product['stock_status_id'],
                'product_id' => $product['product_id'],
                );
            } else {
            $AvailArray = false;
            }

           if($AvailArray) {
                $avail_product_quantity =  $this->load->controller('extension/module/avail/GetProductStatus',$AvailArray);
           }  else {
               $avail_product_quantity = false;
           }
        
			$data['products'][] = array(
 'avail_product_quantity'	  => $avail_product_quantity,
				'id' => $id,
				'name' => $name,
				'costPerItem' => $product['price'] * $order['currency_value'],
				'amount' => $product['quantity'],
				'description' => $description,
			);
		}

		foreach($order_totals as $order_total){
			if($order_total['code']=='coupon'){
				$coupon_discount = $order_total['value'] * $order['currency_value'];
				$coupon_discount = -$coupon_discount;
				if($coupon_discount!=0){
					$coupon_title = htmlspecialchars_decode($order_total['title']);

          if(!empty($result['product_id'])){
            $AvailArray = Array(
                'quantity' => $result['quantity'],
                'stock_status_id' => $result['stock_status_id'],
                'product_id' => $result['product_id'],
                );
            } else if(!empty($product_info['product_id'])){
             $AvailArray = Array(
                'quantity' => $product_info['quantity'],
                'stock_status_id' => $product_info['stock_status_id'],
                'product_id' => $product_info['product_id'],
                );
            } else if(!empty($product['product_id'])){
            $AvailArray = Array(
                'quantity' => $product['quantity'],
                'stock_status_id' => $product['stock_status_id'],
                'product_id' => $product['product_id'],
                );
            } else {
            $AvailArray = false;
            }

           if($AvailArray) {
                $avail_product_quantity =  $this->load->controller('extension/module/avail/GetProductStatus',$AvailArray);
           }  else {
               $avail_product_quantity = false;
           }
        
					$data['products'][] = array(
 'avail_product_quantity'	  => $avail_product_quantity,
						'id' => 'COUPON',
						'name' => 'КУПОН',
						'costPerItem' => '0',
						'discount' => $coupon_discount,
						'amount' => 1,
						'description' => $coupon_title,
					);
				}
			}
			if($order_total['code']=='voucher'){
				$voucher_discount = $order_total['value'] * $order['currency_value'];
				$voucher_discount = -$voucher_discount;
				if($voucher_discount!=0){
					$voucher_title = htmlspecialchars_decode($order_total['title']);

          if(!empty($result['product_id'])){
            $AvailArray = Array(
                'quantity' => $result['quantity'],
                'stock_status_id' => $result['stock_status_id'],
                'product_id' => $result['product_id'],
                );
            } else if(!empty($product_info['product_id'])){
             $AvailArray = Array(
                'quantity' => $product_info['quantity'],
                'stock_status_id' => $product_info['stock_status_id'],
                'product_id' => $product_info['product_id'],
                );
            } else if(!empty($product['product_id'])){
            $AvailArray = Array(
                'quantity' => $product['quantity'],
                'stock_status_id' => $product['stock_status_id'],
                'product_id' => $product['product_id'],
                );
            } else {
            $AvailArray = false;
            }

           if($AvailArray) {
                $avail_product_quantity =  $this->load->controller('extension/module/avail/GetProductStatus',$AvailArray);
           }  else {
               $avail_product_quantity = false;
           }
        
					$data['products'][] = array(
 'avail_product_quantity'	  => $avail_product_quantity,
						'id' => 'VOUCHER',
						'name' => 'ПОДАРОЧНЫЙ СЕРТИФИКАТ',
						'costPerItem' => '0',
						'discount' => $voucher_discount,
						'amount' => 1,
						'description' => $voucher_title,
					);
				}
			}
			if($order_total['code']=='shoputils_cumulative_discounts'){
				$cumulative_discounts = $order_total['value'] * $order['currency_value'];
				$cumulative_discounts = -$cumulative_discounts;
				if($cumulative_discounts!=0){
					$cumulative_title = htmlspecialchars_decode($order_total['title']);

          if(!empty($result['product_id'])){
            $AvailArray = Array(
                'quantity' => $result['quantity'],
                'stock_status_id' => $result['stock_status_id'],
                'product_id' => $result['product_id'],
                );
            } else if(!empty($product_info['product_id'])){
             $AvailArray = Array(
                'quantity' => $product_info['quantity'],
                'stock_status_id' => $product_info['stock_status_id'],
                'product_id' => $product_info['product_id'],
                );
            } else if(!empty($product['product_id'])){
            $AvailArray = Array(
                'quantity' => $product['quantity'],
                'stock_status_id' => $product['stock_status_id'],
                'product_id' => $product['product_id'],
                );
            } else {
            $AvailArray = false;
            }

           if($AvailArray) {
                $avail_product_quantity =  $this->load->controller('extension/module/avail/GetProductStatus',$AvailArray);
           }  else {
               $avail_product_quantity = false;
           }
        
					$data['products'][] = array(
 'avail_product_quantity'	  => $avail_product_quantity,
						'id' => 'cumulative_discounts',
						'name' => 'Накопительная скидка',
						'costPerItem' => '0',
						'discount' => $cumulative_discounts,
						'amount' => 1,
						'description' => $cumulative_title,
					);
				}
			}
			if($order_total['code']=='shipping'){
				/*
				$shipping_price = (int)($order_total['value']);
				if($shipping_price!=0){
					$shipping_title = htmlspecialchars_decode($order_total['title']);

          if(!empty($result['product_id'])){
            $AvailArray = Array(
                'quantity' => $result['quantity'],
                'stock_status_id' => $result['stock_status_id'],
                'product_id' => $result['product_id'],
                );
            } else if(!empty($product_info['product_id'])){
             $AvailArray = Array(
                'quantity' => $product_info['quantity'],
                'stock_status_id' => $product_info['stock_status_id'],
                'product_id' => $product_info['product_id'],
                );
            } else if(!empty($product['product_id'])){
            $AvailArray = Array(
                'quantity' => $product['quantity'],
                'stock_status_id' => $product['stock_status_id'],
                'product_id' => $product['product_id'],
                );
            } else {
            $AvailArray = false;
            }

           if($AvailArray) {
                $avail_product_quantity =  $this->load->controller('extension/module/avail/GetProductStatus',$AvailArray);
           }  else {
               $avail_product_quantity = false;
           }
        
					$data['products'][] = array(
 'avail_product_quantity'	  => $avail_product_quantity,
						'id' => 'DELIVERY',
						'name' => 'ДОСТАВКА',
						'costPerItem' => $shipping_price,
						'discount' => 0,
						'amount' => 1,
						'description' => $shipping_title,
					);
				}
				*/
			}
		}

		$shipping_method = trim(htmlspecialchars_decode($order['shipping_method']));
		$shipping_code = trim(htmlspecialchars_decode($order['shipping_code']));
		$match_shipping_methods = $this->config->get('module_salesdrive_match_shipping_methods');
		$shipping_code_trim = preg_replace('/^(.*)\..*$/','$1',$shipping_code);
		if(isset($match_shipping_methods[$shipping_code_trim])){
			$shipping_method = $match_shipping_methods[$shipping_code_trim];
		}
		
		$payment_method = trim(htmlspecialchars_decode($order['payment_method']));
		$payment_code = trim(htmlspecialchars_decode($order['payment_code']));
		$match_payment_methods = $this->config->get('module_salesdrive_match_payment_methods');
		if(isset($match_payment_methods[$payment_code])){
			$payment_method = $match_payment_methods[$payment_code];
		}
		
		$comment = trim(htmlspecialchars_decode($order['comment']));

		$shipping_country = trim(htmlspecialchars_decode($order['shipping_country']));
		$shipping_postcode = trim(htmlspecialchars_decode($order['shipping_postcode']));
		$shipping_zone = trim(htmlspecialchars_decode($order['shipping_zone']));
		$shipping_city = trim(htmlspecialchars_decode($order['shipping_city']));
		$shipping_address_1 = trim(htmlspecialchars_decode($order['shipping_address_1']));
		$shipping_address_2 = trim(htmlspecialchars_decode($order['shipping_address_2']));
		$shipping_address = $shipping_city;
		if($shipping_address_1){
			$shipping_address .= ', '.$shipping_address_1;
		}
		if($shipping_address_2){
			$shipping_address .= ', '.$shipping_address_2;
		}
		if($shipping_zone){
			$shipping_address = $shipping_zone.', '.$shipping_address;
		}
		if($shipping_postcode){
			$shipping_address = $shipping_address.', '.$shipping_postcode;
		}

		$data['novaposhta']['ServiceType'] = 'WarehouseWarehouse';
		$data['novaposhta']['city'] = $shipping_zone;
		$data['novaposhta']['WarehouseNumber'] = $shipping_city;

		$data['ukrposhta']['ServiceType'] = 'WarehouseWarehouse';
		$data['ukrposhta']['WarehouseNumber'] = $shipping_postcode;


		$data['shipping_address'] = $shipping_address;

		$data['shipping_method'] = $shipping_method;
		$data['payment_method'] = $payment_method;
		$voronka_field = trim((string)$this->config->get('module_salesdrive_voronka_field'));
		$voronka_value = trim((string)$this->config->get(($payment_code == 'with_nds') ? 'module_salesdrive_voronka_nds' : 'module_salesdrive_voronka_default'));
		if ($voronka_field !== '' && $voronka_value !== '' && !isset($data[$voronka_field])) {
			$data[$voronka_field] = $voronka_value;
		}
		$data['comment'] = $comment;

		// simplecustom order
		$this->load->model('tool/simplecustom');
		$simplecustom_order = $this->model_tool_simplecustom->getCustomFields('order', $order_id);
		if ( isset($simplecustom_order['zvon']) && !empty($simplecustom_order['zvon']) ){
			$data["vamPerezvonit"] = $simplecustom_order['zvon']; // Отчество
		}

		// Payer company and another recipient from Simple checkout fields (raw values, not radio labels).
		$simple_fields_query = $this->db->query("SELECT * FROM `" . DB_PREFIX . "order_simple_fields` WHERE order_id = '" . (int)$order_id . "'");

		if ($simple_fields_query->num_rows) {
			$simple_fields = $simple_fields_query->row;
			$comment_extra = array();

			if (isset($simple_fields['payer_type']) && $simple_fields['payer_type'] == '2' && !empty($simple_fields['field20'])) {
				$company_name = htmlspecialchars_decode($simple_fields['field20']);
				$company_code = isset($simple_fields['payer_edrpou']) ? htmlspecialchars_decode($simple_fields['payer_edrpou']) : '';
				$data['company'] = $company_name;
				$data['counterparty'] = array(
					'name' => $company_name,
					'code' => $company_code
				);
				$comment_extra['text_comment_payer'] = array($company_name, $company_code);
			}

			// The SD contact stays the buyer; the recipient goes to the order field "polucatel".
			if (isset($simple_fields['recipient_other']) && $simple_fields['recipient_other'] == '1' && !empty($simple_fields['recipient_lastname'])) {
				$recipient_name = htmlspecialchars_decode(trim($simple_fields['recipient_lastname'] . ' ' . $simple_fields['recipient_firstname']));
				$recipient_phone = htmlspecialchars_decode($simple_fields['recipient_phone']);
				$data['polucatel'] = $recipient_name . ', ' . $recipient_phone;
				$comment_extra['text_comment_recipient'] = array($recipient_name, $recipient_phone);
			}

			// The payer/recipient lines in the order comment are for the OpenCart admin only; SD gets them as fields.
			if ($comment_extra) {
				$skip_lines = array();

				foreach (array('uk-ua', 'ru-ru') as $language_code) {
					$comment_language = new Language($language_code);
					$comment_language->load('checkout/simplecheckout');

					foreach ($comment_extra as $language_key => $language_args) {
						$skip_lines[] = vsprintf($comment_language->get($language_key), $language_args);
					}
				}

				$comment_lines = explode("\n", str_replace("\r", '', $data['comment']));
				$data['comment'] = trim(implode("\n", array_diff($comment_lines, $skip_lines)));
			}
		}
		
		// DEBUG
/*
		$handle = fopen(dirname(__FILE__).'/salesdrive_log.txt', "a");
		$date = date('m/d/Y h:i:s a', time());
		ob_start();
		print($date.". ".$_SERVER['REMOTE_ADDR']."\n");

		print("ORDER:\n");
		print_r($order_totals);

		$htmlStr = ob_get_contents()."\n";
		ob_end_clean(); 
		fwrite($handle,$htmlStr);		
*/
		$data['prodex24page'] = isset($_SERVER['HTTP_REFERER']) ? $_SERVER['HTTP_REFERER'] : '';

		$site = isset($_SERVER['HTTP_HOST']) ? $_SERVER['HTTP_HOST'] : '';
		$site = preg_replace('/^www\./','',$site);
		$data['sajt'] = $site;
		
		// если указаны utm-cookies, то использовать cookies. Иначе использовать $order['custom_field']
		if(
			isset($_COOKIE["salesdrive_full"]) || 
			isset($_COOKIE["salesdrive_source"]) ||
			isset($_COOKIE["salesdrive_medium"]) ||
			isset($_COOKIE["salesdrive_campaign"]) ||
			isset($_COOKIE["salesdrive_content"]) ||
			isset($_COOKIE["salesdrive_term"])
		){
			$data['prodex24source_full'] = isset($_COOKIE['salesdrive_full']) ? $_COOKIE['salesdrive_full'] : '';
			$data['prodex24source'] = isset($_COOKIE['salesdrive_source']) ? $_COOKIE['salesdrive_source'] : '';
			$data['prodex24medium'] = isset($_COOKIE['salesdrive_medium']) ? $_COOKIE['salesdrive_medium'] : '';
			$data['prodex24campaign'] = isset($_COOKIE['salesdrive_campaign']) ? $_COOKIE['salesdrive_campaign'] : '';
			$data['prodex24content'] = isset($_COOKIE['salesdrive_content']) ? $_COOKIE['salesdrive_content'] : '';
			$data['prodex24term'] = isset($_COOKIE['salesdrive_term']) ? $_COOKIE['salesdrive_term'] : '';
		}
		else{
			$data['prodex24source_full'] = isset($order_custom_field['salesdrive_full']) ? $order_custom_field['salesdrive_full'] : '';
			$data['prodex24source'] = isset($order_custom_field['salesdrive_source']) ? $order_custom_field['salesdrive_source'] : '';
			$data['prodex24medium'] = isset($order_custom_field['salesdrive_medium']) ? $order_custom_field['salesdrive_medium'] : '';
			$data['prodex24campaign'] = isset($order_custom_field['salesdrive_campaign']) ? $order_custom_field['salesdrive_campaign'] : '';
			$data['prodex24content'] = isset($order_custom_field['salesdrive_content']) ? $order_custom_field['salesdrive_content'] : '';
			$data['prodex24term'] = isset($order_custom_field['salesdrive_term']) ? $order_custom_field['salesdrive_term'] : '';
		}
	

		return $data;
	}

	// ---- Order queue: oc_salesdrive_order ----
	// SalesDrive creates a NEW order on every /handler/ call, and an HTTP 500 or a timeout does not prove that
	// nothing was created. So: one atomic claim per push, a lookup by externalId before every repeated send,
	// a limited number of attempts, and one e-mail to the store when the site gives up.

	// Minutes to wait after failed attempt N (index N-1). The last attempt is number count + 1.
	private $retry_delays = array(1, 2, 5, 10, 20, 30);

	private function maxAttempts() {
		return count($this->retry_delays) + 1;
	}

	// Returns 'fresh' (never tried: nothing can exist in SalesDrive yet), 'retry' (an earlier attempt exists
	// or a 'sending' claim went stale: look the order up first) or '' (already sent, given up, or being sent now).
	private function claimOrder($order_id) {
		$this->db->query("INSERT IGNORE INTO `" . DB_PREFIX . "salesdrive_order` (`order_id`, `status`, `attempts`, `created_at`, `updated_at`) VALUES ('" . (int)$order_id . "', 'pending', 0, NOW(), NOW())");

		$this->db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET `status` = 'sending', `updated_at` = NOW() WHERE `order_id` = '" . (int)$order_id . "' AND `status` = 'pending' AND `attempts` = 0");
		if ($this->db->countAffected() > 0) {
			return 'fresh';
		}

		$this->db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET `status` = 'sending', `updated_at` = NOW() WHERE `order_id` = '" . (int)$order_id . "' AND (`status` IN ('pending', 'error') OR (`status` = 'sending' AND `updated_at` < NOW() - INTERVAL 5 MINUTE))");
		if ($this->db->countAffected() > 0) {
			return 'retry';
		}

		return '';
	}

	private function getQueueRow($order_id) {
		$query = $this->db->query("SELECT * FROM `" . DB_PREFIX . "salesdrive_order` WHERE `order_id` = '" . (int)$order_id . "'");

		return $query->row;
	}

	// Tests put a fake client into the registry under 'salesdrive_client'.
	private function getClient() {
		if ($this->registry->has('salesdrive_client')) {
			return $this->registry->get('salesdrive_client');
		}

		$this->load->library('salesdrive');

		return new Salesdrive($this->config->get('module_salesdrive_domain'), $this->config->get('module_salesdrive_key'));
	}

	private function pushOrder($order_id) {
		$claim = $this->claimOrder($order_id);
		if ($claim === '') {
			return array('ok' => false, 'skipped' => true);
		}

		$client = $this->getClient();

		if ($claim === 'retry') {
			$existing = $client->findOrderIdByExternalId($order_id, (string)$this->config->get('salesdrive_queue_api_key'));
			if ($existing === null) {
				return $this->markResult($order_id, array('ok' => false, 'orderId' => null, 'error' => 'lookup by externalId failed, not sent'));
			}
			if ($existing > 0) {
				return $this->markResult($order_id, array('ok' => true, 'orderId' => $existing, 'error' => ''));
			}
		}

		$row = $this->getQueueRow($order_id);
		$data = !empty($row['payload']) ? json_decode($row['payload'], true) : null;

		if (!is_array($data)) {
			$data = $this->buildOrderData($order_id);
			if (!$data) {
				return $this->markResult($order_id, array('ok' => false, 'orderId' => null, 'error' => 'order not found'));
			}

			$payload = json_encode($data, JSON_UNESCAPED_UNICODE);
			if ($payload !== false) {
				$this->db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET `payload` = '" . $this->db->escape($payload) . "' WHERE `order_id` = '" . (int)$order_id . "'");
			}
		}

		return $this->markResult($order_id, $client->addOrder($data));
	}

	private function markResult($order_id, $result) {
		$row = $this->getQueueRow($order_id);
		$attempts = ($row ? (int)$row['attempts'] : 0) + 1;
		$error = isset($result['error']) ? (string)$result['error'] : '';

		if (!empty($result['ok'])) {
			$sd_order_id = !empty($result['orderId']) ? (int)$result['orderId'] : 0;
			$this->db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET `status` = 'sent', `sd_order_id` = " . ($sd_order_id ? $sd_order_id : 'NULL') . ", `attempts` = " . $attempts . ", `last_error` = '', `next_attempt_at` = NULL, `updated_at` = NOW() WHERE `order_id` = '" . (int)$order_id . "'");
		} elseif ($attempts >= $this->maxAttempts()) {
			$this->db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET `status` = 'failed', `attempts` = " . $attempts . ", `last_error` = '" . $this->db->escape($error) . "', `next_attempt_at` = NULL, `updated_at` = NOW() WHERE `order_id` = '" . (int)$order_id . "'");
			$this->sendFailureAlert($order_id, $attempts, $error);
		} else {
			$delay = $this->retry_delays[$attempts - 1];
			$this->db->query("UPDATE `" . DB_PREFIX . "salesdrive_order` SET `status` = 'error', `attempts` = " . $attempts . ", `last_error` = '" . $this->db->escape($error) . "', `next_attempt_at` = NOW() + INTERVAL " . (int)$delay . " MINUTE, `updated_at` = NOW() WHERE `order_id` = '" . (int)$order_id . "'");
		}

		return $result;
	}

	// Sent once, when the site stops trying: from then on the order has to be entered in SalesDrive by hand,
	// and no later retry can create a duplicate of that manual order.
	private function sendFailureAlert($order_id, $attempts, $error) {
		$to = trim((string)$this->config->get('salesdrive_queue_alert_email'));
		if ($to === '') {
			$to = trim((string)$this->config->get('config_email'));
		}
		if ($to === '') {
			return;
		}

		try {
			$this->load->model('checkout/order');
			$order = $this->model_checkout_order->getOrder($order_id);

			$language = new Language('uk-ua');
			$language->load('extension/module/salesdrive');

			$admin_link = HTTPS_SERVER . 'admin/index.php?route=sale/order/info&order_id=' . (int)$order_id;

			$lines = array();
			$lines[] = sprintf($language->get('text_alert_intro'), (int)$order_id, (int)$attempts);
			$lines[] = '<b>' . $language->get('text_alert_action') . '</b>';
			if ($order) {
				$lines[] = $language->get('text_alert_date') . ': ' . htmlspecialchars($order['date_added'], ENT_QUOTES, 'UTF-8');
				$lines[] = $language->get('text_alert_customer') . ': ' . htmlspecialchars(trim($order['firstname'] . ' ' . $order['lastname']) . ', ' . $order['telephone'], ENT_QUOTES, 'UTF-8');
				$lines[] = $language->get('text_alert_total') . ': ' . htmlspecialchars($this->currency->format($order['total'], $order['currency_code'], $order['currency_value']), ENT_QUOTES, 'UTF-8');
				$lines[] = $language->get('text_alert_payment') . ': ' . htmlspecialchars(trim(preg_replace('/\s+/', ' ', strip_tags(html_entity_decode($order['payment_method'], ENT_QUOTES, 'UTF-8')))), ENT_QUOTES, 'UTF-8');
				$lines[] = $language->get('text_alert_shipping') . ': ' . htmlspecialchars(trim(preg_replace('/\s+/', ' ', strip_tags(html_entity_decode($order['shipping_method'], ENT_QUOTES, 'UTF-8')))), ENT_QUOTES, 'UTF-8');
			}
			$lines[] = $language->get('text_alert_error') . ': ' . htmlspecialchars($error, ENT_QUOTES, 'UTF-8');
			$lines[] = '<a href="' . htmlspecialchars($admin_link, ENT_QUOTES, 'UTF-8') . '">' . $language->get('text_alert_link') . '</a>';

			$mail = new Mail($this->config->get('config_mail_engine'));
			$mail->parameter = $this->config->get('config_mail_parameter');
			$mail->smtp_hostname = $this->config->get('config_mail_smtp_hostname');
			$mail->smtp_username = $this->config->get('config_mail_smtp_username');
			$mail->smtp_password = html_entity_decode($this->config->get('config_mail_smtp_password'), ENT_QUOTES, 'UTF-8');
			$mail->smtp_port = $this->config->get('config_mail_smtp_port');
			$mail->smtp_timeout = $this->config->get('config_mail_smtp_timeout');

			$mail->setTo($to);
			$mail->setFrom($this->config->get('config_email'));
			$mail->setSender(html_entity_decode($this->config->get('config_name'), ENT_QUOTES, 'UTF-8'));
			$mail->setSubject(sprintf($language->get('text_alert_subject'), (int)$order_id));
			$mail->setHtml('<p>' . implode('</p><p>', $lines) . '</p>');
			$mail->send();
		} catch (\Throwable $e) {
			if (defined('DIR_LOGS')) {
				@file_put_contents(DIR_LOGS . 'salesdrive.log', date('Y-m-d H:i:s') . ' alert order ' . (int)$order_id . ' | mail: ' . $e->getMessage() . "\n", FILE_APPEND | LOCK_EX);
			}
		}
	}

	// Cron, every minute: index.php?route=extension/module/salesdrive/cron&key=<salesdrive_queue_cron_key>
	// Picks failed attempts that are due, claims older than 5 minutes (a push that died), and confirmed orders
	// whose push never started (the event did not run). Unconfirmed orders (status 0) are never sent.
	public function cron() {
		$this->response->addHeader('Content-Type: text/plain; charset=utf-8');
		$this->response->addHeader('Cache-Control: no-store, no-cache, must-revalidate');
		$this->response->addHeader('X-LiteSpeed-Cache-Control: no-cache');

		$key = (string)$this->config->get('salesdrive_queue_cron_key');
		$given = isset($this->request->get['key']) ? (string)$this->request->get['key'] : '';
		if ($key === '' || !hash_equals($key, $given)) {
			$this->response->addHeader('HTTP/1.1 403 Forbidden');
			$this->response->setOutput('Forbidden');
			return;
		}

		if ($this->config->get('module_salesdrive_status') != 1) {
			$this->response->setOutput('SalesDrive module disabled');
			return;
		}

		$query = $this->db->query("SELECT s.`order_id` FROM `" . DB_PREFIX . "salesdrive_order` s JOIN `" . DB_PREFIX . "order` o ON o.`order_id` = s.`order_id`
			WHERE (s.`status` = 'error' AND s.`next_attempt_at` <= NOW())
			   OR (s.`status` = 'sending' AND s.`updated_at` < NOW() - INTERVAL 5 MINUTE)
			   OR (s.`status` = 'pending' AND s.`attempts` = 0 AND o.`order_status_id` > 0 AND s.`created_at` < NOW() - INTERVAL 5 MINUTE AND s.`created_at` > NOW() - INTERVAL 3 DAY)
			ORDER BY s.`updated_at` ASC LIMIT 10");

		$sent = 0;
		$failed = 0;
		foreach ($query->rows as $row) {
			$result = $this->pushOrder((int)$row['order_id']);
			if (!empty($result['skipped'])) {
				continue;
			}
			if (!empty($result['ok'])) {
				$sent++;
			} else {
				$failed++;
			}
		}

		$this->response->setOutput(date('Y-m-d H:i:s') . ' candidates=' . count($query->rows) . ' sent=' . $sent . ' failed=' . $failed . "\n");
	}

	private function getVirtualProductData($product_data, $options) {
		$product_options = $this->model_catalog_product->getProductOptions($product_data['id']);
		$this->sortOptions($product_options);

		foreach ($product_options as $option) {
			if(count($option['product_option_value']) > 0) {
				$id = $product_data['id'].'_'.$option['option_id'];
				$model = $product_data['model'].'_'.$option['option_id'];
				$sku = $product_data['sku'].'_'.$option['option_id'];

				foreach ($option['product_option_value'] as $k => $option_value) {
					if (in_array($option_value['product_option_value_id'], array_column($options, 'product_option_value_id'))) {
						$product_data = array(
							'id' => $id.'-'.$option_value['option_value_id'],
							'model' => $model.'-'.$option_value['option_value_id'],
							'sku' => $sku.'-'.$option_value['option_value_id'],
							'product_id' => $product_data['id'],
							'name' => $product_data['name'].' '.$option_value['name'],
						);
					}
				}
			}
		}

		return $product_data;
	}

	public function update(){
		$time_start = time();
		$product_bind = $this->config->get('module_salesdrive_product_bind') ? $this->config->get('module_salesdrive_product_bind') : 'id';
		$feed = $this->config->get('module_salesdrive_feed');
		$xml = file_get_contents($feed);
		$xml = new SimpleXMLElement($xml);
		$offers = $xml->shop->offers;
		$time_finish_xml_import = time();
		$n = count($offers->offer);
		$updated = 0;
		$product_qty = [];
		$whereClauseProductsArray = [];
		for ($i = 0; $i < $n; $i++) {
			$sql = '';
			$opencart_product_ids = '';
			$product_ids_to_update = '';
			$offer = $offers->offer[ $i ];
			$id = (string)$offer['id'];
			$quantity = (int)$offer->quantity_in_stock;
			$ids = explode('_', $id);
			$product_id = (string)$ids[0];
			if(count($ids) == 1){
				if($product_bind=='id'){
					$sql = "SELECT `product_id` FROM `" . DB_PREFIX . "product` WHERE `product_id` = '" . $product_id . "' AND `quantity` != " . $quantity;
				}
				if($product_bind=='model'){
					$sql = "SELECT `product_id` FROM `" . DB_PREFIX . "product` WHERE `model` = '" . $product_id . "' AND `quantity` != " . $quantity;
				}
				if($product_bind=='sku'){
					$sql = "SELECT `product_id` FROM `" . DB_PREFIX . "product` WHERE `sku` = '" . $product_id . "' AND `quantity` != ". $quantity;
				}
				$result = $this->db->query($sql);
				if($result->num_rows){
					$product_ids_to_update = implode(', ', array_column($result->rows,'product_id'));
					$sql = "UPDATE `" . DB_PREFIX . "product` SET `quantity` = '" . $quantity . "' WHERE `product_id` IN (" . $product_ids_to_update . ")";
					$this->db->query($sql);
					$updated++;
				}				
			}
			elseif(count($ids) == 2){
				$options = explode('-', $ids[1]);
				if(count($options) == 2){
					if($product_bind=='id'){
						$opencart_product_ids = $product_id;
					}
					if($product_bind=='model'){
						$findProducts = $this->db->query("SELECT product_id FROM " . DB_PREFIX . "product WHERE `model` = '" . $product_id . "'");
						if($findProducts->num_rows){
							$opencart_product_ids = implode(', ', array_column($findProducts->rows,'product_id'));
						}
					}
					if($product_bind=='sku'){
						$findProducts = $this->db->query("SELECT product_id FROM " . DB_PREFIX . "product WHERE `sku` = '" . $product_id . "'");
						if($findProducts->num_rows){
							$opencart_product_ids = implode(', ', array_column($findProducts->rows,'product_id'));
						}
					}
					if($opencart_product_ids){
						$sql = "SELECT `product_id`,`option_id`,`option_value_id` FROM `" . DB_PREFIX . "product_option_value` WHERE 
						`product_id` IN(".$opencart_product_ids.") AND 
						`option_id` = '" . (int)$options[0] . "' AND 
						`option_value_id` = '" . (int)$options[1] . "' AND
						`quantity` != ". $quantity;
						$result = $this->db->query($sql);
						if($result->num_rows){
							$product_ids_to_update = implode(', ', array_column($result->rows,'product_id'));
							$sql = "UPDATE `" . DB_PREFIX . "product_option_value` 
							SET `quantity` = '" . $quantity . "' 
							WHERE `product_id` IN(" . $product_ids_to_update . ") 
							AND `option_id` = '" . (int)$options[0] . "' 
							AND `option_value_id` = '" . (int)$options[1] . "'";
							$this->db->query($sql);
							$updated += $result->num_rows;
						}				
					}
				}
				if(!isset($product_qty[$product_id])){
					$product_qty[$product_id] = $quantity;
				}
				else{
					$product_qty[$product_id]+=$quantity;
				}
			}
		}
		
		// Update product quantity as a sum of options' quantity
		foreach($product_qty as $product_id => $quantity){
			$sql = '';
			if($product_bind=='id'){
				$sql = "SELECT `product_id` FROM `" . DB_PREFIX . "product` WHERE `product_id` = '" . $product_id . "' AND `quantity` != " . $quantity;
			}
			if($product_bind=='model'){
				$sql = "SELECT `product_id` FROM `" . DB_PREFIX . "product` WHERE `model` = '" . $product_id . "' AND `quantity` != " . $quantity;
			}
			if($product_bind=='sku'){
				$sql = "SELECT `product_id` FROM `" . DB_PREFIX . "product` WHERE `sku` = '" . $product_id . "' AND `quantity` != ". $quantity;
			}
			$result = $this->db->query($sql);
			if($result->num_rows){
				$product_ids_to_update = implode(', ', array_column($result->rows,'product_id'));
				$sql = "UPDATE `" . DB_PREFIX . "product` SET `quantity` = '" . $quantity . "' WHERE `product_id` IN (" . $product_ids_to_update . ")";
				$this->db->query($sql);
			}				
		}
		
		$time_finish = time();
		echo 'Остатки успешно обновлены! <br>';
		echo 'Всего товаров в YML: ' . $n . '.<br>';
		echo 'Изменены остатки по товарам: ' . $updated . '.<br>';
		echo 'Время получения YML: ' . ($time_finish_xml_import - $time_start) . '<br>';
		echo 'Время на обновление остатков: ' . ($time_finish - $time_finish_xml_import) . '<br>';
		echo 'Время всего: ' . ($time_finish - $time_start) . '<br>';
	}
	
	public function setOrderStatus(){
		if(empty($_GET['formKey'])){
			echo 'formKey не передано в веб-хуке.';
			die();
		};
		$module_salesdrive_key = $this->config->get('module_salesdrive_key');
		if(empty($module_salesdrive_key)){
			echo 'На сайте не указан ключ формы в настройках модуля SalesDrive.';
			die();
		}
		if($_GET['formKey'] != $module_salesdrive_key){
			echo 'Ключ формы в веб-хуке не совпадает с ключом формы на сайте в настройках модуля SalesDrive.';
			die();
		}
		
		$match_order_statuses = $this->config->get('module_salesdrive_match_order_statuses') ? $this->config->get('module_salesdrive_match_order_statuses') : [];
		if(empty($match_order_statuses)){
			echo 'Сопоставление статусов SalesDrive и OpenCart не задано.';
			die();
		};
		$json = file_get_contents('php://input');
		$json = json_decode($json, true);
		if(json_last_error() != JSON_ERROR_NONE){
			echo 'Received invalid json.';
			die();
		}
		if(empty($json['data'])){
			echo 'json[data] не задано.';
			die();
		}
		$data = $json['data'];
		if(empty($data['externalId'])){
			echo 'externalId не задано.';
			die();
		}
		if(empty($data['statusId'])){
			echo 'statusId не задано.';
			die();
		}
		if(empty($match_order_statuses[$data['statusId']])){
			echo 'Не найдено соответствие для статуса SalesDrive id='.$data['statusId'].'.';
			die();
		}
		$order_id = $data['externalId'];
		$order_status_id = $match_order_statuses[$data['statusId']];

		$this->load->model('checkout/order');
		
		$order = $this->model_checkout_order->getOrder($order_id);
		if(!$order){
			echo 'Заказ с id='.$order_id.' не найден.';
			die();
		}
		
		$this->model_checkout_order->addOrderHistory($order_id, $order_status_id);
		
		echo 'Статус на OpenCart успешно изменен на order_status_id='.$order_status_id.'.';
		
	}
	
	// Save utm data to $order['custom_field']
	public function eventAddOrder($route = false, $order_info = false, $order_id = false) {
		// Queue the order the moment it exists, so the cron can still send it if the push on confirmation never runs.
		if ($this->config->get('module_salesdrive_status') == 1 && (int)$order_id > 0) {
			$this->db->query("INSERT IGNORE INTO `" . DB_PREFIX . "salesdrive_order` (`order_id`, `status`, `attempts`, `created_at`, `updated_at`) VALUES ('" . (int)$order_id . "', 'pending', 0, NOW(), NOW())");
		}

		if(isset($order_info[0]['custom_field'])){
			$data['custom_field'] = $order_info[0]['custom_field'];
		}
		else{
			$data['custom_field'] = [];
		}
		if(isset($_COOKIE["prodex24source_full"]) && strpos($_COOKIE["prodex24source_full"],'secure.wayforpay.com')===false){
			$data['custom_field']['prodex24source_full'] = $_COOKIE["prodex24source_full"];
		}
		if(isset($_COOKIE["prodex24source"])){
			$data['custom_field']['prodex24source'] = $_COOKIE["prodex24source"];
		}
		if(isset($_COOKIE["prodex24medium"])){
			$data['custom_field']['prodex24medium'] = $_COOKIE["prodex24medium"];
		}
		if(isset($_COOKIE["prodex24campaign"])){
			$data['custom_field']['prodex24campaign'] = $_COOKIE["prodex24campaign"];
		}
		if(isset($_COOKIE["prodex24content"])){
			$data['custom_field']['prodex24content'] = $_COOKIE["prodex24content"];
		}
		if(isset($_COOKIE["prodex24term"])){
			$data['custom_field']['prodex24term'] = $_COOKIE["prodex24term"];
		}
		$this->db->query("UPDATE `" . DB_PREFIX . "order` SET custom_field = '" . $this->db->escape(json_encode($data['custom_field'])) . "' WHERE order_id = '" . (int)$order_id . "'");		
	}

	private function sortOptions(&$product_options){
		usort($product_options, function ($a, $b){
			if($a["option_id"] == $b["option_id"]){
				return 0;
			}
			return ($a["option_id"] < $b["option_id"]) ? -1 : 1;
		});
	}
	
}