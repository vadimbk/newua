# New VIROK cards: names, attributes and texts (rules for the writing agents)

Task: for every code of your read file (`save/virok_new_20261222/read_<group>.txt`) write one `card(...)` call into your
module `scripts/virok_enrich/n_<group>.py`. Russian (RU) and Ukrainian (UK) texts of the shop radio-shop.com.ua (Kyiv).
You write everything yourself, by reading; no other model, no web. Change no other file.

```python
from newlib import card, NEWNAME, YES, NO
card('83V204', 'RU name', 'UK name',
     [('Класс защиты', 'FFP2'), ('Клапан выдоха', 'есть', 'є'), ('Комплектация', 'респиратор; ...', 'респіратор; ...'),
      ('Назначение', 'RU sentence', 'UK sentence')],
     ['RU paragraph 1', 'RU paragraph 2', 'UK paragraph 1', 'UK paragraph 2'])
```
Cards of one series (same product, only sizes differ) may be written by a loop over a list of (code, numbers) inside the
module; the text then differs in the numbers and in what the numbers change (use, size of work), not only in the digits.

## Facts
- Only facts of the read file: feed name, feed text, site names and texts. The `[50]`, `[36/180]` at the end of feed names
  are the supplier's box quantity: never use them. "УП 12 шт", "100 шт", "2 шт.(№1+№2)", "кпл. 7 од." are what the buyer gets: keep.
- No number, material, standard, size or property that the read file does not give. General knowledge of the product type
  (what a trowel or a chalk is for, how to use it safely) is allowed in prose, without numbers.
- A sibling card of the shop (section SIBLINGS of the read file) is a model of style and attribute names; its numbers are
  not facts of your card.
- Brand: VIROK, unless the name gives another trademark of the goods (NINJA, TRIDENT, SAMURAI, CANADA). "BOSCH", "Makita",
  "DeWALT", "STANLEY", "YATO", "B+D" in the carbon brushes are the tools they fit, not the maker: write "для Bosch" etc.
- Facts that contradict each other between the feed and the site: take the feed name, write the conflict into
  `save/virok_new_20261222/conflicts_<group>.txt` (code, what differs), do not guess.

## Names
- RU: `<Type in natural Russian> <trademark> <main parameters>, <code>`, e.g. `Кельма штукатурная VIROK PROFI 100 мм, нержавеющая сталь, 14V310`,
  `Щетки угольные VIROK 6,3x16x22 мм для Bosch (1607014145), 31V004`, `Хомут-стяжка нейлоновый UV черный 300x4,8 мм, 100 шт., OKUV30\5`.
  UK: the same in Ukrainian (`Кельма штукатурна VIROK PROFI 100 мм, нержавіюча сталь, 14V310`). Code exactly as in the read file, last.
- Up to about 110 characters. No "TM", no "Ø=" (write "Ø 60 мм"), no "L=" / "b=" / "h=" / "l=" leftovers: write the words
  ("ширина 60 мм", "длина 1,5 м"), "x" (Latin) between sizes, decimal comma ("2,4 мм"), no box quantities.
- Series must be named alike: the same word order, only the numbers differ.

## Attributes
- `(RU name, ru value[, uk value])`. RU names: first the names of `save/virok_new_20261222/catattr.tsv` for your category
  (letter by letter, with their units), then any name of `save/virok_new_20261222/attr_all.tsv` (RU<TAB>UK<TAB>products, all names
  of the shop). A new name only when nothing there means the same: add it once as `NEWNAME['RU'] = 'UK'` at the top of your module.
- A unit in the name (`Длина, мм`) means a bare number in the value (`600`). Decimal comma.
- Values in lower case except names and abbreviations; RU value without Ukrainian letters, UK value without ы э ё ъ.
- Typical rows: type, size or length, width, weight, material (blade, handle), thread, class of protection, colour,
  quantity in the pack ("Количество в упаковке, шт" when the buyer gets several), compatibility (carbon brushes: tool
  brand and original code). Kit ("Комплектация") only when the buyer gets several things (head + handle, set + holder).
  Purpose ("Назначение") on every card: one RU sentence and its UK pair, without the product name.
- No country, no guarantee, no price, no stock, no box quantity, no supplier code as an attribute.

## Texts
- Two paragraphs RU (together 330-900 characters) and the same two in UK (same facts, same numbers). The code appears in
  the first paragraph of both languages. First paragraph: what it is and its main facts; second: use, handling, care, safety.
- Plain text, no HTML, no lists, no < > &. Straight quotes only (" and '), no typographic quotes, no long dashes: use a comma,
  a colon or " - ".
- Banned (RU and UK): незаменимый, идеальный, отличный выбор, высочайший, наилучший, широкий спектр, являться, являтися,
  повинен/повинна/повинно (write "має бути"), на протязі, при роботі, наступний, найкращий, гарантия/гарантія,
  наличие/наявність, купить, скидка/знижка, станок (UK: верстат). No sales phrases, no "в нашем магазине".
- UK in natural Ukrainian (not a word-by-word copy of Russian): "у Києві та в усій Україні" if a city is ever named,
  "доставка до", "має бути".

## Finish
Run `python3 scripts/virok_enrich/new_content.py save/virok_new_20261222 check <group>`: it checks your module and prints the
remarks (numbers that no source holds, RU/UK differences, wrong letters, banned words, lengths, unknown attribute names).
Fix every remark by changing your module (a number from a sibling is not a fact). Final report: number of cards, new
attribute names, conflicts. Nothing else.
