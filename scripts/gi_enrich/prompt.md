# Text rules for Grand Instrument (GI-) product cards

Input: jobs.json, one job per series (cards whose names differ only in sizes). Output: texts.json,
`{"<job key>": {"ru": "<html>", "uk": "<html>", "use_ru": "<sentence or empty>", "use_uk": "<sentence or empty>"}}`.
One answer per job, written once. Russian and Ukrainian say the same.

## The text (ru, uk)
- 2 to 4 short paragraphs `<p>...</p>`, about 60 to 150 words per language. Plain HTML: only `<p>`, `<strong>` at most once. No headings, no lists.
- What the product is, how it is built and what that gives in work, taken from the facts of the job:
  supplier_text, feed_text, old_text, features, maker_site_en (English facts of the maker, translate the meaning).
- Do not repeat the characteristics: no sizes, weights, ranges, pressures, speeds, voltages or other values from the
  characteristics list. Write about the design and use in words ("ударный механизм с двойным молотом", "кейс для хранения").
- A series text fits every card of the job: no size, code or value of one card. The brand may be named.
- Only facts of the job. Never invent materials, standards, warranty, country, accessories or comparisons with other models.
  When the texts contradict the characteristics (other speed, other torque), leave that fact out.
- No advertising: no "лучший", "один из лучших", "незаменимый помощник", "высокое качество", no shop names, prices, delivery, stock.
- Do not list the kit and do not write about the purpose here: the script adds "Комплектация" (list) and "Назначение" (paragraph).
- Ukrainian: natural Ukrainian, not a word-for-word copy of the Russian. "має бути", never "повинно"; never "наявність";
  "у Києві та в усій Україні" if a city is ever needed (normally not).
- Straight quotes only: `"` and `'`, never typographic ones. Inch sign: `1/2"`.

## The purpose sentence (use_ru, use_uk)
- Only when purpose_tags are given, else empty strings.
- One sentence: RU "Подходит для ..." / UK "Підходить для ..." ("Подходят" / "Підходять" when the name is plural, e.g. "Сверла").
  Turn the tags into normal grammar: "Для автомобиля, Для автосервиса, Для гаража, Профессиональный" ->
  "Подходит для обслуживания автомобиля в гараже и в автосервисе, для профессиональной работы."
  Keep every tag, add nothing.
