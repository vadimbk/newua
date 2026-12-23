# Rules: BAKU cards (one pass, one answer per card)

Batch folder: `jobs.json` {pid: job} and `attr_names.txt` (RU <TAB> UK attribute names the shop already uses; take the pair from here when the meaning and unit fit).
Job: `name`; `text_ru`, `text_uk` = the full current card text (tables flattened to lines); `cur_attrs` [[id, RU name, UK name, RU value, UK value]];
`maker` {match exact|series, note, specs, text} = the maker's page; `supplier` = supplier text; `dealers` = facts found at dealers. Any of the last three may be absent.

Answer per card: {"attrs": [[RU name, UK name, RU value, UK value], ...], "ext": [same form], "del_ids": [], "kit_ru": [], "kit_uk": [],
"purpose_ru": "", "purpose_uk": "", "func_ru": [], "func_uk": [], "text_ru": "<p>..</p>", "text_uk": "<p>..</p>", "conflicts": []}

## Facts
- Order of trust: the card (name, text, cur_attrs), then maker match=exact, then supplier, then dealers. `series` = family page: take only what is common to the
  whole family (material, design), never sizes or variants. Read `note`: it names wrong rows of the page.
- Every number and fact of the current text and cur_attrs must survive in your answer (attrs, ext, kit, func or text). If a source disagrees with the
  card, keep the card and write it into `conflicts` ("Мощность: card 120 Вт, maker 60 Вт"). Never guess, never add knowledge of your own.
- Not used at all: MOQ, packing quantity, OEM, warranty, certificates, delivery, prices, shop names, 110 V / US variants, "20W/30W/40W" lists.

## Attributes
- All technical parameters go to `attrs`, one parameter per row; keep correct cur_attrs rows with the same names and values. `del_ids` = ids of
  cur_attrs rows not repeated in `attrs`/`ext` (glued, duplicate, kit, purpose rows; their facts go to the right place).
- `ext` = rare parameters of this product type (seldom found in attr_names.txt). Name up to 64 characters.
- Unit after a comma in the name when the value is a bare number ("Мощность, Вт" = "60"), else in the value. Units: Вт, В, А, мм, г, кг, л, мл, кГц, л/мин, °C.
- Always give the type, the model and the colour/material when a source states them. No kit, purpose or functions in attributes.

## Text
- `text`: 1-3 short `<p>` (40-120 words per language; fewer when there are few facts): what it is, design, how it works. Mention the model as in `name`.
  No values that are in attributes, no headings, lists, tables, praise or advertising.
- `purpose`: one plain sentence or two: what it is for; "" when no source says it. `kit`: one string per item, "Паяльная станция - 1 шт." / "Паяльна станція - 1 шт.";
  quantities only when a source gives them; [] when unknown. `func`: functions as short items (auto power-off, memory channels); [] when none. Do not repeat these in `text`.
- Usage, care and safety notes of the current text stay in `text`.
- RU and UK carry the same facts. Natural Ukrainian: "має бути", never "повинно"; never "наявність"; "паяльник", "припій", "жало".
- Straight quotes only, plain hyphen, no < > & characters outside the `<p>` tags (write "до", "от", "и").
