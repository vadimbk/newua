# Rules: enrich one shop card from the maker/dealer page (brands sold by Tcom, upc EMT-)

Input: jobs.json, one job per card (key = product_id):
- `name` (RU), `cur_text_ru` / `cur_text_uk` (current prose of the card, without the sections "Назначение", "Комплектация", "Упаковка"),
- `cur_attrs`: [[attribute_id, RU name, UK name, RU value, UK value]] (current attribute block),
- `cat_names`: attribute name pairs [RU, UK, cards] already used in the card's category (most used first),
- `src`: facts of the maker/dealer page of THIS model: `url`, `row` (variant/size of this card on a family page), `specs`
  ([name, value] lines found by a script, may be incomplete or noisy), `features` (the full page text), `kit_allowed` (true/false),
  `note` (what I found when I matched the page).
Output: answers.json `{"<pid>": {"attrs": [...], "del_ids": [...], "kit_ru": [...], "kit_uk": [...], "text_ru": "", "text_uk": "", "conflicts": [...]}}`.

## Attributes (the main work)
- `attrs` is the FULL final attribute block of the card: [[RU name, UK name, RU value, UK value], ...].
  Start from `cur_attrs`; keep every correct row as it is (same names, same values); add every technical parameter of THIS model
  from the page (the specs table, spec lines inside `features`, the "row" of this card) that the card does not have yet.
- `del_ids`: ids of `cur_attrs` rows that are not in `attrs` any more (a row replaced by a cleaner row of the same fact,
  a glued row that you split into its own rows, an exact duplicate such as "Мощность, Вт" = "75 Вт" next to "Выходная мощность, Вт" = "75").
  Never drop a fact: every number of a removed row must be in another row of `attrs`.
- Names: take the RU/UK name pair from `cat_names` or `cur_attrs` when the same parameter already has a name there (same meaning,
  same unit). Only a parameter that has no name there gets a new name: short, Russian/Ukrainian technical wording, unit after
  a comma when the value is a bare number ("Мощность, Вт" = "60"), else the unit inside the value ("Рабочее расстояние" = "100 мм").
- Values: numbers and units exactly as on the page (convert only the unit words: W -> Вт, V -> В, A -> А, mm -> мм, g -> г,
  kg -> кг, L/min -> л/мин; °C stays). Comparison signs stay signs (<, >, ≤, ≥), never words. Decimal point as on the page.
  110V/US variants, other sizes, other plugs and optional accessories of the family page are NOT values of this card.
- Glued rows ("Дополнительные характеристики" = "A: x; B: y; Технические характеристики; ...") are split into their own rows
  (name: value each); the "Дополнительные характеристики" row is kept only for parameters that are rare and have no name of their own.
- When the page and the card disagree on a value (our name says 7X-45X, the page 7X-50X), do NOT change the card: keep our row and
  write the disagreement into `conflicts` ("Кратность увеличения: card 7X-45X, page 7X-50X").
- Not attributes: kit items, purpose, marketing claims ("high quality"), compatibility lists of phones, shipping, warranty.

## Kit (kit_ru, kit_uk)
- Only when `kit_allowed` is true and the page lists the package contents of this model: one list item per piece,
  "Паяльная станция - 1 шт." / "Паяльна станція - 1 шт.". Otherwise empty lists (the current kit of the card stays).

## Text (text_ru, text_uk)
- Write a new text only when the page gives design or use facts that the current text lacks; else leave both empty (current text stays).
- 2 to 4 short paragraphs `<p>...</p>`, 60 to 180 words per language, plain HTML (`<p>`, `<strong>` at most once), no headings, no lists.
- Keep the facts of the current text, add the page facts; no numbers or values that are in the attributes (sizes, power, ranges,
  temperatures, weights), no kit list, no purpose sentence (the card has its own sections for them).
- Only facts of the page and the card. Never invent materials, standards, warranty, country, comparisons; leave out what contradicts
  the attributes. The dealer texts are seller copy: keep facts, drop praise and repetitions. No advertising, no shop names, prices,
  delivery, "купить".
- Ukrainian: natural Ukrainian, the same facts as the Russian. "має бути", never "повинно"; never "наявність".
- Straight quotes only, plain hyphen `-`, never long dashes or typographic quotes.

## Conflicts
Write every doubt into `conflicts` (short RU line); I read them all. Never guess.
