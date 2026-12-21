<?php
class ModelCatalogManufacturer extends Model {
	public function getManufacturerDescription($manufacturer_id) {
		$query = $this->db->query("SELECT description, meta_description, custom_title FROM " . DB_PREFIX . "manufacturer_description WHERE manufacturer_id = '" . (int)$manufacturer_id . "' AND language_id = '" . (int)$this->config->get('config_language_id') . "'");

		return $query->row;
	}

	// Every category (with its parents) that holds products of the brand; the filters match getProducts(), so totals equal the listing
	public function getManufacturerCategoryTotals($manufacturer_id) {
		$query = $this->db->query("SELECT c.category_id, c.parent_id, cd.name, COUNT(DISTINCT p.product_id) AS total FROM " . DB_PREFIX . "product p INNER JOIN " . DB_PREFIX . "product_to_store p2s ON (p2s.product_id = p.product_id) INNER JOIN " . DB_PREFIX . "product_to_category p2c ON (p2c.product_id = p.product_id) INNER JOIN " . DB_PREFIX . "category_path cp ON (cp.category_id = p2c.category_id) INNER JOIN " . DB_PREFIX . "category c ON (c.category_id = cp.path_id) INNER JOIN " . DB_PREFIX . "category_description cd ON (cd.category_id = c.category_id) WHERE p.manufacturer_id = '" . (int)$manufacturer_id . "' AND p.status = '1' AND p.date_available <= NOW() AND p2s.store_id = '" . (int)$this->config->get('config_store_id') . "' AND c.status = '1' AND cd.language_id = '" . (int)$this->config->get('config_language_id') . "' GROUP BY c.category_id, c.parent_id, cd.name ORDER BY total DESC, cd.name ASC");

		return $query->rows;
	}


				public function getManufacturerCategories($manufacturer_id) {
				    $query = $this->db->query("
				        SELECT 
				        DISTINCT c.category_id,cd.name
				        FROM
				        ". DB_PREFIX . "manufacturer m 
				        LEFT JOIN ". DB_PREFIX. "product p ON (m.manufacturer_id = p.manufacturer_id)
				        LEFT JOIN ". DB_PREFIX. "product_to_category p2c ON (p2c.product_id = p.product_id)
				        LEFT JOIN ". DB_PREFIX. "category c ON (c.category_id = p2c.category_id)
				        LEFT JOIN ". DB_PREFIX. "category_description cd ON (cd.category_id = p2c.category_id)
				        WHERE
				        p.status = 1
				        AND m.manufacturer_id = '".(int)$manufacturer_id."'
				        AND c.status= 1
						AND cd.language_id = '" . (int)$this->config->get('config_language_id')."'
				        ");

				    return $query->rows;
				}
			
	public function getManufacturer($manufacturer_id) {
		$query = $this->db->query("SELECT * FROM " . DB_PREFIX . "manufacturer m LEFT JOIN " . DB_PREFIX . "manufacturer_to_store m2s ON (m.manufacturer_id = m2s.manufacturer_id) WHERE m.manufacturer_id = '" . (int)$manufacturer_id . "' AND m2s.store_id = '" . (int)$this->config->get('config_store_id') . "'");

		return $query->row;
	}

	public function getManufacturers($data = array()) {
		if ($data) {
			$sql = "SELECT * FROM " . DB_PREFIX . "manufacturer m LEFT JOIN " . DB_PREFIX . "manufacturer_to_store m2s ON (m.manufacturer_id = m2s.manufacturer_id) WHERE m2s.store_id = '" . (int)$this->config->get('config_store_id') . "'";

			$sort_data = array(
				'name',
				'sort_order'
			);

			if (isset($data['sort']) && in_array($data['sort'], $sort_data)) {
				$sql .= " ORDER BY " . $data['sort'];
			} else {
				$sql .= " ORDER BY name";
			}

			if (isset($data['order']) && ($data['order'] == 'DESC')) {
				$sql .= " DESC";
			} else {
				$sql .= " ASC";
			}

			if (isset($data['start']) || isset($data['limit'])) {
				if ($data['start'] < 0) {
					$data['start'] = 0;
				}

				if ($data['limit'] < 1) {
					$data['limit'] = 20;
				}

				$sql .= " LIMIT " . (int)$data['start'] . "," . (int)$data['limit'];
			}

			$query = $this->db->query($sql);

			return $query->rows;
		} else {
			$manufacturer_data = $this->cache->get('manufacturer.' . (int)$this->config->get('config_store_id'));

			if (!$manufacturer_data) {
				$query = $this->db->query("SELECT * FROM " . DB_PREFIX . "manufacturer m LEFT JOIN " . DB_PREFIX . "manufacturer_to_store m2s ON (m.manufacturer_id = m2s.manufacturer_id) WHERE m2s.store_id = '" . (int)$this->config->get('config_store_id') . "' ORDER BY name");

				$manufacturer_data = $query->rows;

				$this->cache->set('manufacturer.' . (int)$this->config->get('config_store_id'), $manufacturer_data);
			}

			return $manufacturer_data;
		}
	}
}