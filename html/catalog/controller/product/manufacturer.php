<?php
class ControllerProductManufacturer extends Controller {
	public function index() {
		$this->load->language('product/manufacturer');

		$this->load->model('catalog/manufacturer');

		$this->load->model('tool/image');

		$this->document->setTitle($this->language->get('heading_title'));

		$data['breadcrumbs'] = array();

		$data['breadcrumbs'][] = array(
			'text' => $this->language->get('text_home'),
			'href' => $this->url->link('common/home')
		);

		$data['breadcrumbs'][] = array(
			'text' => $this->language->get('text_brand'),
			'href' => $this->url->link('product/manufacturer')
		);

		$data['categories'] = array();

		$results = $this->model_catalog_manufacturer->getManufacturers();

		foreach ($results as $result) {
			if (is_numeric(utf8_substr($result['name'], 0, 1))) {
				$key = '0 - 9';
			} else {
				$key = utf8_substr(utf8_strtoupper($result['name']), 0, 1);
			}

			if (!isset($data['categories'][$key])) {
				$data['categories'][$key]['name'] = $key;
			}

			$data['categories'][$key]['manufacturer'][] = array(
				'name' => $result['name'],
				'href' => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $result['manufacturer_id'])
			);
		}

		$data['continue'] = $this->url->link('common/home');

		$data['column_left'] = $this->load->controller('common/column_left');
		$data['column_right'] = $this->load->controller('common/column_right');
		$data['content_top'] = $this->load->controller('common/content_top');
		$data['content_bottom'] = $this->load->controller('common/content_bottom');
		$data['footer'] = $this->load->controller('common/footer');
		$data['header'] = $this->load->controller('common/header');

		$this->response->setOutput($this->load->view('product/manufacturer_list', $data));
	}

	public function info() {
		$this->load->language('product/manufacturer');

		$this->load->model('catalog/manufacturer');

		$this->load->model('catalog/product');

		$this->load->model('tool/image');

		if (isset($this->request->get['manufacturer_id'])) {
			$manufacturer_id = (int)$this->request->get['manufacturer_id'];
		} else {
			$manufacturer_id = 0;
		}

		if (isset($this->request->get['sort'])) {
			$sort = $this->request->get['sort'];
		} else {
			$sort = 'p.sort_order';
		}

		if (isset($this->request->get['order'])) {
			$order = $this->request->get['order'];
		} else {
			$order = 'ASC';
		}

		if (isset($this->request->get['page'])) {
			$page = $this->request->get['page'];
		} else {
			$page = 1;
		}

		if (isset($this->request->get['limit'])) {
			$limit = (int)$this->request->get['limit'];
		} else {
			$limit = (int)$this->config->get('theme_' . $this->config->get('config_theme') . '_product_limit');
		}

		$data['breadcrumbs'] = array();

		$data['breadcrumbs'][] = array(
			'text' => $this->language->get('text_home'),
			'href' => $this->url->link('common/home')
		);

		$data['breadcrumbs'][] = array(
			'text' => $this->language->get('text_brand'),
			'href' => $this->url->link('product/manufacturer')
		);

		$manufacturer_info = $this->model_catalog_manufacturer->getManufacturer($manufacturer_id);

		if ($manufacturer_info) {
			// Category tree of the brand; the selected category is kept in sort, limit and page links
			$brand_category_id = isset($this->request->get['category_id']) ? (int)$this->request->get['category_id'] : 0;
			$category_url = $brand_category_id ? '&category_id=' . $brand_category_id : '';
			$category_rows = $this->model_catalog_manufacturer->getManufacturerCategoryTotals($manufacturer_id);

			foreach ($category_rows as $category_row) {
				$categories[$category_row['category_id']] = $category_row['name'];
			}

			$data['category_tree'] = $this->getCategoryTree($category_rows, $manufacturer_id, $brand_category_id);
			// Brand logo above the heading, fitted into 200x56
			$data['brand_logo'] = array();
			$logo_size = $manufacturer_info['image'] && is_file(DIR_IMAGE . $manufacturer_info['image']) ? getimagesize(DIR_IMAGE . $manufacturer_info['image']) : false;

			if ($logo_size) {
				$logo_scale = min(200 / $logo_size[0], 56 / $logo_size[1], 1);

				$data['brand_logo'] = array(
					'src'    => 'image/' . str_replace(' ', '%20', $manufacturer_info['image']),
					'name'   => $manufacturer_info['name'],
					'width'  => round($logo_size[0] * $logo_scale),
					'height' => round($logo_size[1] * $logo_scale)
				);
			}

			$data['category_reset'] = $brand_category_id ? $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $manufacturer_id, true) : '';

			$this->document->setTitle($manufacturer_info['name']);

			$url = '';

			/*if (isset($this->request->get['sort'])) {
				$url .= '&sort=' . $this->request->get['sort'];
			}

			if (isset($this->request->get['order'])) {
				$url .= '&order=' . $this->request->get['order'];
			}*/

			/*if (isset($this->request->get['page'])) {
				$url .= '&page=' . $this->request->get['page'];
			}*/

			/*if (isset($this->request->get['limit'])) {
				$url .= '&limit=' . $this->request->get['limit'];
			}*/

			$data['breadcrumbs'][] = array(
				'text' => $manufacturer_info['name'],
				'href' => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . $url)
			);

			$data['heading_title'] = $manufacturer_info['name'];

			$data['text_compare'] = sprintf($this->language->get('text_compare'), (isset($this->session->data['compare']) ? count($this->session->data['compare']) : 0));

			$data['compare'] = $this->url->link('product/compare');

			$data['products'] = array();

			$filter_data = array(
				'filter_manufacturer_id' => $manufacturer_id,
				'sort'                   => $sort,
				'order'                  => $order,
				'start'                  => ($page - 1) * $limit,
				'limit'                  => $limit
			);

			$product_total = $this->model_catalog_product->getTotalProducts($filter_data);

			// A list page past the last one, or a page number that is not a positive integer, does not exist: answer 404 (SEO, 2026-12-22).
			if (isset($this->request->get['page'])) {
				$page_raw = $this->request->get['page'];

				if (!is_string($page_raw) || !preg_match('/^[1-9][0-9]{0,8}\z/', $page_raw) || ((int)$limit > 0 && (int)$page_raw > max(1, (int)ceil($product_total / (int)$limit)))) {
					return $this->load->controller('error/not_found');
				}
			}

			$results = $this->model_catalog_product->getProducts($filter_data);

			foreach ($results as $result) {
				if ($result['image']) {
					$image = $this->model_tool_image->resize($result['image'], $this->config->get('theme_' . $this->config->get('config_theme') . '_image_product_width'), $this->config->get('theme_' . $this->config->get('config_theme') . '_image_product_height'));
				} else {
					$image = $this->model_tool_image->resize('placeholder.png', $this->config->get('theme_' . $this->config->get('config_theme') . '_image_product_width'), $this->config->get('theme_' . $this->config->get('config_theme') . '_image_product_height'));
				}

				if ($this->customer->isLogged() || !$this->config->get('config_customer_price')) {
					$price = $this->currency->format($this->tax->calculate($result['price'], $result['tax_class_id'], $this->config->get('config_tax')), $this->session->data['currency']);
				} else {
					$price = false;
				}

				if ((float)$result['special']) {
					$special = $this->currency->format($this->tax->calculate($result['special'], $result['tax_class_id'], $this->config->get('config_tax')), $this->session->data['currency']);
				} else {
					$special = false;
				}

				if ($this->config->get('config_tax')) {
					$tax = $this->currency->format((float)$result['special'] ? $result['special'] : $result['price'], $this->session->data['currency']);
				} else {
					$tax = false;
				}

				if ($this->config->get('config_review_status')) {
					$rating = (int)$result['rating'];
				} else {
					$rating = false;
				}

				$data['products'][] = array(
					'product_id'  => $result['product_id'],
					'thumb'       => $image,
					'name'        => $result['name'],
					'description' => utf8_substr(trim(strip_tags(html_entity_decode($result['description'], ENT_QUOTES, 'UTF-8'))), 0, $this->config->get('theme_' . $this->config->get('config_theme') . '_product_description_length')) . '..',
					'price'       => $price,
					'sku'         => $result['sku'],
					'stock_status'=> $result['stock_status'],
					'quantity' 	  => $result['quantity'],
					'special'     => $special,
					'tax'         => $tax,
					'minimum'     => $result['minimum'] > 0 ? $result['minimum'] : 1,
					'rating'      => $result['rating'],
					'href'        => $this->url->link('product/product', 'manufacturer_id=' . $result['manufacturer_id'] . '&product_id=' . $result['product_id'] . $url)
				);
			}

			$url = '';

			if (isset($this->request->get['limit'])) {
				$url .= '&limit=' . $this->request->get['limit'];
			}

			$url .= $category_url;

			$data['sorts'] = array();

			/*$data['sorts'][] = array(
				'text'  => $this->language->get('text_default'),
				'value' => 'p.sort_order-ASC',
				'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=p.sort_order&order=ASC' . $url)
			);*/
			
			$data['sorts'][] = array(
					'text'  => $this->language->get('text_bestseller'),
					'value' => 'bestseller-DESC',
					'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=bestseller&order=DESC' . $url)
			);
			
			$data['sorts'][] = array(
					'text'  => $this->language->get('text_special'),
					'value' => 'special-DESC',
					'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=special&order=DESC' . $url)
			);
			
			
			$data['sorts'][] = array(
					'text'  => $this->language->get('text_review'),
					'value' => 'rating-DESC',
					'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=rating&order=DESC' . $url)
			);

			$data['sorts'][] = array(
				'text'  => $this->language->get('text_name_asc'),
				'value' => 'pd.name-ASC',
				'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=pd.name&order=ASC' . $url)
			);

			$data['sorts'][] = array(
				'text'  => $this->language->get('text_name_desc'),
				'value' => 'pd.name-DESC',
				'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=pd.name&order=DESC' . $url)
			);

			$data['sorts'][] = array(
				'text'  => $this->language->get('text_price_asc'),
				'value' => 'p.price-ASC',
				'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=p.price&order=ASC' . $url)
			);

			$data['sorts'][] = array(
				'text'  => $this->language->get('text_price_desc'),
				'value' => 'p.price-DESC',
				'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=p.price&order=DESC' . $url)
			);

			/*if ($this->config->get('config_review_status')) {
				$data['sorts'][] = array(
					'text'  => $this->language->get('text_rating_desc'),
					'value' => 'rating-DESC',
					'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=rating&order=DESC' . $url)
				);

				$data['sorts'][] = array(
					'text'  => $this->language->get('text_rating_asc'),
					'value' => 'rating-ASC',
					'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=rating&order=ASC' . $url)
				);
			}

			$data['sorts'][] = array(
				'text'  => $this->language->get('text_model_asc'),
				'value' => 'p.model-ASC',
				'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=p.model&order=ASC' . $url)
			);

			$data['sorts'][] = array(
				'text'  => $this->language->get('text_model_desc'),
				'value' => 'p.model-DESC',
				'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . '&sort=p.model&order=DESC' . $url)
			);*/

			$url = '';

			/*if (isset($this->request->get['sort'])) {
				$url .= '&sort=' . $this->request->get['sort'];
			}

			if (isset($this->request->get['order'])) {
				$url .= '&order=' . $this->request->get['order'];
			}*/

			$url .= $category_url;

			$data['limits'] = array();

			$limits = array_unique(array($this->config->get('theme_' . $this->config->get('config_theme') . '_product_limit'), 25, 50, 75, 100));

			sort($limits);

			foreach($limits as $value) {
				$data['limits'][] = array(
					'text'  => $value,
					'value' => $value,
					'href'  => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . $url . '&limit=' . $value)
				);
			}

			$url = '';

			/*if (isset($this->request->get['sort'])) {
				$url .= '&sort=' . $this->request->get['sort'];
			}

			if (isset($this->request->get['order'])) {
				$url .= '&order=' . $this->request->get['order'];
			}

			if (isset($this->request->get['limit'])) {
				$url .= '&limit=' . $this->request->get['limit'];
			}*/

			$pagination = new Pagination();
			$pagination->total = $product_total;
			$pagination->page = $page;
			$pagination->limit = $limit;
			$pagination->url = $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . $category_url . $url . '&page={page}');

			$data['pagination'] = $pagination->render();

			$data['results'] = sprintf($this->language->get('text_pagination'), ($product_total) ? (($page - 1) * $limit) + 1 : 0, ((($page - 1) * $limit) > ($product_total - $limit)) ? $product_total : ((($page - 1) * $limit) + $limit), $product_total, ceil($product_total / $limit));

			// http://googlewebmastercentral.blogspot.com/2011/09/pagination-with-relnext-and-relprev.html
			if ($page == 1) {
			    $this->document->addLink($this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'], true), 'canonical');
			} else {
				$this->document->addLink($this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . $url . '&page='. $page, true), 'canonical');
			}
			
			if ($page > 1) {
			    $this->document->addLink($this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . $url . '&page='. (($page - 2) ? '&page='. ($page - 1) : ''), true), 'prev');
			}

			if ($limit && ceil($product_total / $limit) > $page) {
			    $this->document->addLink($this->url->link('product/manufacturer/info', 'manufacturer_id=' . $this->request->get['manufacturer_id'] . $url . '&page='. ($page + 1), true), 'next');
			}

			$data['sort'] = $sort;
			$data['order'] = $order;
			$data['limit'] = $limit;

			// Brand text, title and markup: only for brands with a filled title, on the first page of the whole brand
			$data['brand_description'] = '';
			$data['brand_schema'] = '';

			if ($page == 1 && !$brand_category_id) {
				$brand_info = $this->model_catalog_manufacturer->getManufacturerDescription($manufacturer_id);

				if ($brand_info && trim($brand_info['custom_title']) !== '') {
					$data['brand_description'] = html_entity_decode($brand_info['description'], ENT_QUOTES, 'UTF-8');
					$data['brand_schema'] = $this->getBrandSchema($manufacturer_info, $brand_info, $data['products'], $product_total);

					$this->registry->set('brand_title', $brand_info['custom_title']);

					if (trim($brand_info['meta_description']) !== '') {
						$this->document->setDescription($brand_info['meta_description']);
					}
				}
			}

			$data['continue'] = $this->url->link('common/home');

			$data['column_left'] = $this->load->controller('common/column_left');
			$data['column_right'] = $this->load->controller('common/column_right');
			$data['content_top'] = $this->load->controller('common/content_top');
			$data['content_bottom'] = $this->load->controller('common/content_bottom');
			$data['footer'] = $this->load->controller('common/footer');
			$data['header'] = $this->load->controller('common/header');

			$this->response->setOutput($this->load->view('product/manufacturer_info', $data));
		} else {
			$url = '';

			if (isset($this->request->get['manufacturer_id'])) {
				$url .= '&manufacturer_id=' . $this->request->get['manufacturer_id'];
			}

			/*if (isset($this->request->get['sort'])) {
				$url .= '&sort=' . $this->request->get['sort'];
			}

			if (isset($this->request->get['order'])) {
				$url .= '&order=' . $this->request->get['order'];
			}*/

			if (isset($this->request->get['page'])) {
				$url .= '&page=' . $this->request->get['page'];
			}

			/*if (isset($this->request->get['limit'])) {
				$url .= '&limit=' . $this->request->get['limit'];
			}*/

			$data['breadcrumbs'][] = array(
				'text' => $this->language->get('text_error'),
				'href' => $this->url->link('product/manufacturer/info', $url)
			);

			$this->document->setTitle($this->language->get('text_error'));

			$data['heading_title'] = $this->language->get('text_error');

			$data['text_error'] = $this->language->get('text_error');

			$data['continue'] = $this->url->link('common/home');

			$this->response->addHeader($this->request->server['SERVER_PROTOCOL'] . ' 404 Not Found');

			$data['header'] = $this->load->controller('common/header');
			$data['footer'] = $this->load->controller('common/footer');
			$data['column_left'] = $this->load->controller('common/column_left');
			$data['column_right'] = $this->load->controller('common/column_right');
			$data['content_top'] = $this->load->controller('common/content_top');
			$data['content_bottom'] = $this->load->controller('common/content_bottom');

			$this->response->setOutput($this->load->view('error/not_found', $data));
		}
	}

	private function getBrandSchema($manufacturer_info, $brand_info, $products, $product_total) {
		$url = html_entity_decode($this->url->link('product/manufacturer/info', 'manufacturer_id=' . $manufacturer_info['manufacturer_id'], true), ENT_QUOTES, 'UTF-8');
		$name = html_entity_decode($manufacturer_info['name'], ENT_QUOTES, 'UTF-8');

		$brand = array('@type' => 'Brand', '@id' => $url . '#brand', 'name' => $name, 'url' => $url);

		if ($manufacturer_info['image']) {
			$brand['logo'] = $this->config->get('config_ssl') . 'image/' . str_replace(' ', '%20', $manufacturer_info['image']);
		}

		$items = array();

		foreach (array_slice($products, 0, 20) as $index => $product) {
			$items[] = array(
				'@type'    => 'ListItem',
				'position' => $index + 1,
				'name'     => html_entity_decode($product['name'], ENT_QUOTES, 'UTF-8'),
				'url'      => html_entity_decode($this->url->link('product/product', 'product_id=' . $product['product_id'], true), ENT_QUOTES, 'UTF-8')
			);
		}

		return json_encode(array(
			'@context'    => 'https://schema.org',
			'@type'       => 'CollectionPage',
			'@id'         => $url . '#page',
			'name'        => html_entity_decode($brand_info['custom_title'], ENT_QUOTES, 'UTF-8'),
			'description' => html_entity_decode($brand_info['meta_description'], ENT_QUOTES, 'UTF-8'),
			'url'         => $url,
			'inLanguage'  => $this->language->get('code'),
			'isPartOf'    => array('@type' => 'WebSite', 'name' => $this->config->get('config_name'), 'url' => $this->config->get('config_ssl')),
			'about'       => $brand,
			'mainEntity'  => array('@type' => 'ItemList', 'numberOfItems' => (int)$product_total, 'itemListElement' => $items)
		), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_HEX_TAG);
	}

	private function getCategoryTree($rows, $manufacturer_id, $active_id) {
		$parents = array_column($rows, 'parent_id', 'category_id');
		$children = array();

		foreach ($rows as $row) {
			// A category whose parent is disabled becomes a top-level one
			$parent_id = isset($parents[$row['parent_id']]) ? $row['parent_id'] : 0;

			$children[$parent_id][] = $row;
		}

		$leaves = array_diff(array_keys($parents), array_keys($children));

		// One chain of categories with the same products gives nothing to choose from
		if (count($leaves) < 2 && count(array_unique(array_column($rows, 'total'))) < 2) {
			return array();
		}

		// Expanded: the selected category with its parents, or the only top-level section
		$open = array();

		for ($id = $active_id; isset($parents[$id]) && !isset($open[$id]); $id = $parents[$id]) {
			$open[$id] = true;
		}

		if (count($children[0]) == 1) {
			$open[$children[0][0]['category_id']] = true;
		}

		return $this->getCategoryBranch($children, 0, $open, $manufacturer_id, $active_id);
	}

	private function getCategoryBranch($children, $parent_id, $open, $manufacturer_id, $active_id) {
		$branch = array('nodes' => array(), 'more' => 0);

		// Lists longer than 12 show the first 10, the rest goes under the "more" button
		$visible = count($children[$parent_id]) > 12 ? 10 : 12;

		foreach ($children[$parent_id] as $index => $row) {
			$id = $row['category_id'];
			$extra = $index >= $visible && !isset($open[$id]);

			if ($extra) {
				$branch['more']++;
			}

			$branch['nodes'][] = array(
				'name'     => $row['name'],
				'total'    => $row['total'],
				'href'     => $this->url->link('product/manufacturer/info', 'manufacturer_id=' . $manufacturer_id . '&category_id=' . $id, true),
				'active'   => $id == $active_id,
				'open'     => isset($open[$id]),
				'extra'    => $extra,
				'children' => isset($children[$id]) ? $this->getCategoryBranch($children, $id, $open, $manufacturer_id, $active_id) : array()
			);
		}

		return $branch;
	}
}
