<?php
/**
 * look_lat(): Cyrillic look-alike letters in a supplier code -> Latin (EMT "5-0115А" -> "5-0115A"), director 2026-12-29.
 * Not for GI codes: they stay as the supplier writes them (managers search by them, the feed is matched by them).
 */
function look_lat($s) {
    return strtr($s, array('А' => 'A', 'В' => 'B', 'С' => 'C', 'Е' => 'E', 'Н' => 'H', 'К' => 'K', 'М' => 'M', 'О' => 'O', 'Р' => 'P', 'Т' => 'T', 'Х' => 'X', 'І' => 'I',
        'а' => 'a', 'с' => 'c', 'е' => 'e', 'о' => 'o', 'р' => 'p', 'х' => 'x', 'у' => 'y', 'і' => 'i'));
}
