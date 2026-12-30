# UPC unification (director, 2026-12-29)

oc_product.upc: Latin letters, one spelling per supplier prefix (`1А` -> `1A`, `rcs`/`RCS-` -> `RCS`, `PW` -> `PW-<article>`).
A leading `1` marks a code unhooked from the feed and stays. Several codes stay separated by commas.

**Grand Instrument (`GI-`) codes keep their Cyrillic letters**: the feed uses them and managers search by them (director, 2026-12-29).

- Approved list: Google sheet "UPC: старий і новий код (прод, 29.12.2026)" -> tsv (sku, name, old, new, what, how, note).
- `unify.php` plan / apply / rollback by that tsv. Run data: `save/upc_unify_20261229/` (list, backup, journals).
- `../lib/upc_lat.php`: `look_lat()` for EMT codes.
- `../tcom/tcom_stock_sync.php` finds supplier codes with a Cyrillic letter by their Latin form (installed 2026-12-29, it serves the PROD cron).

## Done

- ls and prod 2026-12-29: upc widened to varchar(63), 812 codes written on prod (`apply --all --allow-dup`, Anna reviewed every row).
  Journals `journal_ls_5.json`, `journal_prod.json`, backups `backup_ls.tsv`, `backup_prod.tsv`.
- SalesDrive: 812 barcodes sent with `salesdrive_push.php --barcode-only`. A rollback on the site needs the old barcodes sent again.
- 2026-12-30: 58 bare prefixes without an article got the dash (`GL-` 25, `LP-` 20, `TME-` 9, `GI-` 4), ls, prod and SalesDrive barcodes;
  journals in `save/upc_dash_20261230/`.
  Then bare `EMT-` 7, `RM-` 6, `ALLS-` 1 and 12 `DVS-` -> `DVS`, journals in `save/upc_dash2_20261230/`.
- 2026-12-30: `FLUS-` 41, `AKFIX-` 6, journals in `save/upc_dash3_20261230/`. Two Bosch codes became `1B-`, not `B-`: they are in no
  Bosch price, and the Bosch import zeroes the stock of every `B-%` card before each run.
- 2026-12-30: duplicate and empty SKUs fixed, 7 cards got 68176-68182, journals in `save/sku_dups_20261230/`.
- 2026-12-30: 16 ProWest lights `LL-<model>` became `PW-LL-<model>` (LL is part of the model), journals in `save/upc_ll_20261230/`.
- 2026-12-30: 197 bare `1A` became `1A-` on ls and prod, journals in `save/upc_1a_20261230/`; SalesDrive barcodes sent.
- 2026-12-30: spaces inside 220 `PW-` codes became dashes (the ProWest price writes them with a space: `ZD37 40W` -> `PW-ZD37-40W`), 6 cards with two
  codes and no comma fixed; journals in `save/upc_space_20261230/`. Spaces in `GI-` and `BOC-` codes stay: the imports match by the exact code.
- 2026-12-30: `Zhongdi` added to the upc of every card of the brand (Zhongdi is a direct supplier now), journals in `save/upc_zhongdi_20261230/`.
  Their stock is not updated by feeds any more (Anna's decision). It stands last (`EMT-13-1063, Zhongdi`), but first on cards with an RCS code
  (`Zhongdi, RCS123628`): the RCS import zeroes every upc that starts with `RCS` and then finds a card by the exact code only.
- 2026-12-30: 12 ZD cards moved from the ProWest brand to Zhongdi, `Zhongdi` added to their upc, journals in `save/zhongdi_brand_20261230/`.

## Next run

1. Export the sheet to tsv, `plan` on prod: conflict, missing and differs must be 0 or explained.
2. Between the import crons: backup of product_id, sku, upc; `apply` with a new journal; `plan` again must say 0 to write.
3. `salesdrive_push.php --barcode-only` for the cards of the journal, purge the LSCache by product tags.
