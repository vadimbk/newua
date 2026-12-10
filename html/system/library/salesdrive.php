<?php
/* OpenCart v.2.3, 3.0 */

class Salesdrive 
{
    public $prefix = 'https://'; //HTTP or HTTPS
    protected $product_handler = '/product-handler/';
    protected $category_handler = '/category-handler/';
    protected $order_handler = '/handler/';
    
    protected $errors = array();
   
	protected $last_response = array();
	protected $last_http_code = 0;
	protected $last_body = '';
	protected $timeout = 10;

	private $_domain;
    private $_key;
    
    public function __construct($domain='', $key='')
	{
		$this->_domain = $domain;
		$this->_key = $key;
	}

    //OUT:	returns number of errors
	public function hasErrors()
	{
		return count($this->errors);
	}
	
	//OUT:	returns array of errors
	public function getErrors()
	{
		return $this->errors;
	}

	public function getResponse()
	{
		return $this->last_response;
	}

    public function addOrder($data)
    {
        $values = $data;

        $values['form'] = $this->_key;

        $url = $this->createUrl($this->order_handler);

        $this->execute($url, $values);
    }

	public function saveCategories($data)
    {
        
        $values = array(
            'form' => $this->_key,
            'action' => 'update',
            'category' => $data,
        );
        $url = $this->createUrl($this->category_handler);
        
        $this->execute($url, $values, true);
    }
    
	public function saveProduct($data)
    {
		$values = array(
            'form' => $this->_key,
            'action' => 'update',
            'product' => $data,
        );
        $url = $this->createUrl($this->product_handler);

        $this->execute($url, $values, true);
    }

    public function deleteProduct($data)
    {
		$values = array(
            'form' => $this->_key,
            'action' => 'delete',
            'product' => $data,
        );
        $url = $this->createUrl($this->product_handler);

        $this->execute($url, $values, true);

    }
	
	public function getPaymentMethods(){
		$url = $this->createUrl('/api/payment-methods/');
		$response = $this->executeApi($url);
		return $response;
	}
	
	public function getDeliveryMethods(){
		$url = $this->createUrl('/api/delivery-methods/');
		$response = $this->executeApi($url);
		return $response;
	}
	
	public function getStatuses(){
		$url = $this->createUrl('/api/statuses/');
		$response = $this->executeApi($url);
		return $response;
	}
	
    /**
     * $retry: send once more after a connection error, 429 or 5xx. Only for updates by code (products, categories):
     * an order that timed out may already exist in SalesDrive, so orders are never sent twice.
     * Failures go to storage/logs/salesdrive.log without the key and without customer data.
     */
    protected function execute($actionUrl, $params = array(), $retry = false)
	{
		$this->errors = array();
		$this->last_response = null;

		$body = json_encode($params);
		if ($body === false) {
			$this->fail($actionUrl, $params, 'json: ' . json_last_error_msg());
			return null;
		}

		for ($attempt = 1; ; $attempt++) {
			$ch = curl_init($actionUrl);
			curl_setopt($ch, CURLOPT_RETURNTRANSFER, 1);
			curl_setopt($ch, CURLOPT_HTTPHEADER, array("Content-Type:application/json"));
			curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 30);
			curl_setopt($ch, CURLOPT_POST, 1);
			curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
			curl_setopt($ch, CURLOPT_TIMEOUT, $this->timeout);
			$response = curl_exec($ch);
			$curl_error = curl_errno($ch) ? 'curl ' . curl_errno($ch) . ': ' . curl_error($ch) : '';
			$this->last_http_code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
			curl_close($ch);

			if (!$retry || $attempt > 1 || (!$curl_error && $this->last_http_code != 429 && $this->last_http_code < 500)) {
				break;
			}
			sleep(1);
		}

		$this->last_body = (string)$response;
		$this->last_response = json_decode($this->last_body);

		$status = is_object($this->last_response) && isset($this->last_response->status) ? $this->last_response->status : $this->last_response;
		if ($curl_error) {
			$this->fail($actionUrl, $params, $curl_error);
		} elseif ($this->last_http_code < 200 || $this->last_http_code >= 300 || $status === 'error' || (is_object($this->last_response) && isset($this->last_response->success) && !$this->last_response->success)) {
			$this->fail($actionUrl, $params, 'http ' . $this->last_http_code . ': ' . substr(preg_replace('/\s+/', ' ', strip_tags($this->last_body)), 0, 300));
		}

		return $this->last_response;
	}

	private function fail($actionUrl, $params, $message)
	{
		$this->errors[] = $message;
		$what = '';
		if (isset($params['externalId'])) {
			$what = 'order ' . $params['externalId'];
			$message = preg_replace('/^(http \d+):.*$/s', '$1', $message); // the answer may repeat customer data
		} elseif (isset($params['product']) && is_array($params['product'])) {
			$ids = array();
			foreach ($params['product'] as $product) {
				$ids[] = isset($product['id']) ? $product['id'] : '?';
			}
			$what = $params['action'] . ' ' . count($ids) . ' products: ' . implode(',', array_slice($ids, 0, 100));
		} elseif (isset($params['category'])) {
			$what = 'categories';
		}
		if (defined('DIR_LOGS')) {
			@file_put_contents(DIR_LOGS . 'salesdrive.log', date('Y-m-d H:i:s') . ' ' . parse_url($actionUrl, PHP_URL_PATH) . ' ' . $what . ' | ' . $message . "\n", FILE_APPEND | LOCK_EX);
		}
	}

	public function getHttpCode()
	{
		return $this->last_http_code;
	}

	public function getBody()
	{
		return $this->last_body;
	}

	public function setTimeout($seconds)
	{
		$this->timeout = (int)$seconds;
	}

	private function executeApi($actionUrl, $params = array()){
		$headers = [
			'Content-Type: application/json',
			'Form-Api-Key: '.$this->_key
		];
		$ch = curl_init();
		curl_setopt($ch, CURLOPT_URL, $actionUrl);
		curl_setopt($ch, CURLOPT_RETURNTRANSFER, 1);
		curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
		curl_setopt($ch, CURLOPT_SAFE_UPLOAD, true);
		curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 10);
		curl_setopt($ch, CURLOPT_TIMEOUT, 10);

		$result = curl_exec($ch);
		$error = curl_error($ch);
		$result_decoded = json_decode($result,true);

		return $result_decoded;
	}

	private function createUrl($handler){
        $url = parse_url(trim($this->_domain));
		if(isset($url['host'])){
			$domain = $url['host'];
		}
		else{
			$domain = $url['path'];
		}
        return strtolower($this->prefix) . $domain. $handler;
    }
}