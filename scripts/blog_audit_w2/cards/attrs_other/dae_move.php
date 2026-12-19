<?php
// Shared by merge_dups.php and units_merge.php (2026-12-19): move the DAE module (devos attribute ext) rows of a
// removed attribute to the attribute that takes over its card rows.
/** DAE module rows of attribute $s go to $t (inside the caller's transaction). */
function dae_move($m, $s, $t) {
    $ds = rows($m, "SELECT * FROM oc_dae_attribute WHERE attribute_id=$s");
    if ($ds) {
        if (!rows($m, "SELECT 1 FROM oc_dae_attribute WHERE attribute_id=$t")) q($m, "UPDATE oc_dae_attribute SET attribute_id=$t WHERE attribute_id=$s");
        else {
            $d = $ds[0];
            q($m, "UPDATE oc_dae_attribute SET view_catalog=GREATEST(view_catalog, " . (int)$d['view_catalog'] . "), view_product=GREATEST(view_product, " . (int)$d['view_product'] . "),
                   view_product_tab=GREATEST(view_product_tab, " . (int)$d['view_product_tab'] . ") WHERE attribute_id=$t");
            q($m, "DELETE FROM oc_dae_attribute WHERE attribute_id=$s");
        }
    }
    foreach (rows($m, "SELECT * FROM oc_dae_attribute_description WHERE attribute_id=$s") as $d) {
        $l = (int)$d['language_id'];
        $td = rows($m, "SELECT * FROM oc_dae_attribute_description WHERE attribute_id=$t AND language_id=$l");
        if (!$td) q($m, "UPDATE oc_dae_attribute_description SET attribute_id=$t WHERE attribute_id=$s AND language_id=$l");
        else {
            foreach (array('tooltip', 'short_name') as $f) if (trim((string)$td[0][$f]) === '' && trim((string)$d[$f]) !== '')
                q($m, "UPDATE oc_dae_attribute_description SET $f=" . e($m, $d[$f]) . " WHERE attribute_id=$t AND language_id=$l");
            q($m, "DELETE FROM oc_dae_attribute_description WHERE attribute_id=$s AND language_id=$l");
        }
    }
    $have = array();
    foreach (rows($m, "SELECT text FROM oc_dae_attribute_value_description WHERE attribute_id=$t AND language_id=2") as $r) $have[mb_strtolower(trim(oc_plain($r['text'])))] = true;
    foreach (rows($m, "SELECT v.attribute_value_id id, d.text FROM oc_dae_attribute_value v LEFT JOIN oc_dae_attribute_value_description d ON d.attribute_value_id=v.attribute_value_id AND d.language_id=2 WHERE v.attribute_id=$s") as $v) {
        $k = mb_strtolower(trim(oc_plain((string)$v['text'])));
        if (isset($have[$k])) { q($m, "DELETE FROM oc_dae_attribute_value_description WHERE attribute_value_id={$v['id']}"); q($m, "DELETE FROM oc_dae_attribute_value WHERE attribute_value_id={$v['id']}"); }
        else { q($m, "UPDATE oc_dae_attribute_value SET attribute_id=$t WHERE attribute_value_id={$v['id']}"); q($m, "UPDATE oc_dae_attribute_value_description SET attribute_id=$t WHERE attribute_value_id={$v['id']}"); $have[$k] = true; }
    }
    q($m, "INSERT IGNORE INTO oc_dae_category (category_id, attribute_id) SELECT category_id, $t FROM oc_dae_category WHERE attribute_id=$s");
    q($m, "DELETE FROM oc_dae_category WHERE attribute_id=$s");
    q($m, "INSERT INTO oc_dae_view_attribute_in_category (category_id, attribute_id) SELECT DISTINCT category_id, $t FROM oc_dae_view_attribute_in_category v
           WHERE attribute_id=$s AND NOT EXISTS (SELECT 1 FROM (SELECT category_id FROM oc_dae_view_attribute_in_category WHERE attribute_id=$t) x WHERE x.category_id=v.category_id)");
    q($m, "DELETE FROM oc_dae_view_attribute_in_category WHERE attribute_id=$s");
}
