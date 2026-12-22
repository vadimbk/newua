# Text rules for Tcom (upc EMT-) product cards

Input: jobs.json, one job per series (cards whose names differ only in numbers: sizes, lengths, colours). Output: texts.json,
`{"<job key>": {"ru": "<html>", "uk": "<html>", "use_ru": "<sentence or empty>", "use_uk": "<sentence or empty>"}}`.
One answer per job, written once. Russian and Ukrainian say the same.

## The text (ru, uk)
- 2 to 4 short paragraphs `<p>...</p>`, about 60 to 150 words per language. Plain HTML: only `<p>`, `<strong>` at most once. No headings, no lists.
- What the product is, how it is built and what that gives in work, taken from the facts of the job:
  supplier_text (cables.kiev.ua, RU and UK), supplier2_text_ru (tcom-group.com), our_text (the current card text).
- Do not repeat the characteristics: no sizes, weights, ranges, voltages, currents, temperatures, lengths or other values of the
  characteristics list. Write about the design and the use in words ("позолоченные контакты", "термоклей внутри трубки").
- A series text fits every card of the job: no size, colour, code or value of one card. The brand may be named.
- Only facts of the job. Never invent materials, standards, warranty, country, accessories or comparisons with other models.
  When the texts contradict the characteristics, leave that fact out. The supplier texts are written for sale: keep facts, drop praise.
- No advertising: no "лучший", "незаменимый помощник", "высокое качество", "отличный выбор", no shop names, prices, delivery, stock,
  phone numbers, "купить", "в нашем магазине".
- Do not list the kit and do not write the purpose here: the script adds "Комплектация" (list) and "Назначение" (paragraph).
- Ukrainian: natural Ukrainian, not a word-for-word copy of the Russian. "має бути", never "повинно"; never "наявність"
  (write "Є в продажу" if stock is ever named, normally not).
- Straight quotes only: `"` and `'`, never typographic ones; plain hyphen `-`, never long dashes. Inch sign: `1/2"`.

## The purpose sentence (use_ru, use_uk)
- When purpose_ru (known) is given: one sentence from it. Else one sentence only when the texts of the job say clearly what the
  product is for; else empty strings.
- RU "Подходит для ..." / UK "Підходить для ..." ("Подходят" / "Підходять" when the name is plural). No values, no praise.
