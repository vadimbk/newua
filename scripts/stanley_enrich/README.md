# STANLEY enrichment (2067 cards, manufacturer 300, FatMax included)

Work data: `save/stanley_20261222` (gitignored). State 2026-12-22: ls, prod and SalesDrive done.

1. Facts: `fetch_live.py`, `parse.py` (maker sites), `rozetka.py`, `dealers.py`; ids: `ids_plan.py`.
2. Texts: `text_jobs.py` + `rules_text.txt` -> `texts/part_*/out.tsv`; form check `check_texts.py`.
   The job builder cut old texts at 600-900 characters: `fix_cut_build.py <work>` restores kits and parameters (`texts/fix_cut/fix.tsv`).
3. Photos: `photos_get.py`, `photo_pick.py`, `photo_conv.py` (one process, waits while the load is over 6).
4. `content.py <work>` -> `content.json` (alias, canon, name_tr, val_tr, attr_fix; an empty value in attr_fix drops the row on the site too).
   `lost_final.py <work> <out>`: numbers of the old texts that the finished card lacks; most of the rest are article numbers, cm/mm and superseded sizes.
5. `stanley_enrich.php plan|apply --config=html/config.php --save=<work>`; rollback by journal, the newest first.
6. `purge.py cache <work>/pids.json <work>/slugs.txt delete`, then `live_check.py <work> 40`.

Journals on ls: `before_ls_20261222_231231.json` (texts, attributes), `before_ls_20261222_232634.json` (200 held cards, corrections, photos).
Prod (2026-12-22 23:32): photos `html/image/catalog/product/stanley/m` (348 MB, gitignored) copied first, prod compared with the first ls dump,
then the same `content.json` with `--config=<prod config> --save=<work>/prod`, mpn/EAN by `gtin_mpn/apply.php --db=prod --dir=<work>/prod/ids`,
purge of the prod cache in 6 parts, `live_check.py <work> 40 prod`, `salesdrive_push.php --no-price`. Journals are in `<work>/prod`.
