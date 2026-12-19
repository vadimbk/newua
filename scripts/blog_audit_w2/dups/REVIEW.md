# Duplicate / overlapping blog articles - review 2026-12-19 (prod data)

Data: pairs_prod.txt (dump_pairs.php: views = counter since publication, H1/title/H2), t_<id>.txt (plain RU text),
text overlap by word 4-grams (all pairs < 3% shared - no copied text; the problem is the same search intent),
internal links by links.php. No Search Console data was available - views are cumulative counters, not traffic.

| Pair | Views (since) | Verdict | Proposal |
|---|---|---|---|
| 323 / 337 clamp meters | 640 (2025-09) / 111 (2026-05) | same intent, near-identical H1/title | keep URL 323, move the audited text of 337 (wave 2, 2026-12-18) into 323, 301 337 -> 323 (RU+UK). No internal links to either. |
| 262 / 344 capacitor check | 76756 (2025-01) / 218 (2026-07) | 344 repeats 262's H2 "on the board" | 301 344 -> 262; move 344's unique parts (precautions, symptom table, when to desolder) into 262's on-board section. No internal links. |
| 233 / 295 laser rangefinder | 5089 (2025-04) / 1375 (2023-12) | identical meta title "Kak vybrat lazernyj dalnomer (ruletku)" | 301 295 -> 233; move 295's types section (pulse / interferometric / phase) into 233's "types" H2. Relink: 294 -> 295, 240 and 295 -> 233. |
| 128 / 127 garage lighting | 1923 / 1809 (both 2017-12) | one article split in two parts (2.6k + 3.1k chars) | merge into 128, 301 127 -> 128; 128 links to 127 (remove). |
| 250 / 249 / 251 12->220 V inverters | 14601 / 5114 / 11024 (2023-07) | different angles: general guide / car models / home use | keep all three; sharpen titles/H1 so they stop competing, cross-link; 249 and 251 model sections need a stock check (251 has Suoer SAA-1000C q=0). |
