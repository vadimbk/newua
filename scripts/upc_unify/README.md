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

## Next run

1. Export the sheet to tsv, `plan` on prod: conflict, missing and differs must be 0 or explained.
2. Between the import crons: backup of product_id, sku, upc; `apply` with a new journal; `plan` again must say 0 to write.
3. `salesdrive_push.php --barcode-only` for the cards of the journal, purge the LSCache by product tags.
