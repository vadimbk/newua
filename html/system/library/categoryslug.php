<?php
/**
 * Two UK category slugs belong to two categories each (the slugs themselves must not be changed):
 *   nozhivky            221 hand saws (main)      450 cordless saws (child of 445)
 *   zaryadni-prystroyi  123 chargers (main)       473 chargers for cordless tools (child of 445)
 * The plain address opens the main category; the cordless one lives under its parent:
 * /uk/akumulyatornyj-instrument/nozhivky. RU slugs are unique and are not affected.
 */
class CategorySlug {
	const LANGUAGE_ID = 3;

	// category_id => parent whose slug must stand in the address, main category with the same slug
	private static $shared = array(
		450 => array('parent' => 445, 'main' => 221),
		473 => array('parent' => 445, 'main' => 123)
	);

	/**
	 * Router hook: fix the row found by keyword and drop the parent from the collected path when it is only a part of the address.
	 * The calls in startup/seo_url.php must stay one-liners without braces: modification SeoFix counts the 48th closing brace there.
	 */
	public static function decode($query, &$get) {
		if ($query->num_rows > 1) {
			$path = isset($get['path']) ? $get['path'] : '';

			$query->row = self::pick($query->rows, $path);

			if (self::isNested($query->row['query'], $path)) {
				unset($get['path']);
			}
		}
	}

	/** Choose the oc_seo_url row of a keyword; $path is the category path collected from the address so far. */
	public static function pick($rows, $path) {
		$ids = explode('_', (string)$path);
		$previous = (int)end($ids);
		$main = null;

		foreach ($rows as $row) {
			$id = strpos($row['query'], 'category_id=') === 0 ? (int)substr($row['query'], 12) : 0;

			if (isset(self::$shared[$id])) {
				if (self::$shared[$id]['parent'] === $previous) {
					return $row;
				}
			} elseif ($main === null) {
				$main = $row;
			}
		}

		return $main === null ? $rows[0] : $main;
	}

	/** True when the category was found through its parent: the parent is only a part of the address, not of the path. */
	public static function isNested($query, $path) {
		$id = strpos($query, 'category_id=') === 0 ? (int)substr($query, 12) : 0;
		$ids = explode('_', (string)$path);

		return isset(self::$shared[$id]) && self::$shared[$id]['parent'] === (int)end($ids);
	}

	/** Add the parent in front of a shared category when an address is built. */
	public static function expand($categories, $language_id, $route = 'product/category') {
		if ((int)$language_id !== self::LANGUAGE_ID || $route != 'product/category') {
			return $categories;
		}

		$result = array();

		foreach ($categories as $category) {
			if (isset(self::$shared[(int)$category]) && (int)end($result) !== self::$shared[(int)$category]['parent']) {
				$result[] = self::$shared[(int)$category]['parent'];
			}

			$result[] = $category;
		}

		return $result;
	}

	/** Path found by keywords only (OCFilter) holds both categories of a shared slug: keep the right one. */
	public static function resolvePath($path) {
		$ids = explode('_', (string)$path);

		foreach (self::$shared as $id => $info) {
			if (in_array($id, $ids) && in_array($info['main'], $ids)) {
				if (in_array($info['parent'], $ids)) {
					return (string)$id;
				}

				$ids = array_values(array_diff($ids, array($id)));
			}
		}

		return implode('_', $ids);
	}
}
