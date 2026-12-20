# INTERTOOL bulk update playbook

How to bring the INTERTOOL catalogue on prod (`radioshop`, /var/www/radio-shop.com.ua) and dev
(`ls`, /var/www/ls.radio-shop.com.ua) in line with the supplier feed: add new products, fix
stock and prices, deal with retired and recycled codes. Written after the 2026-11-20 run
(90 new products, run data in `save/intertool_20261120/`).

All CLI commands run with `/usr/local/lsws/lsphp74/bin/php` (called `$PHP` below).

## 1. What runs on its own

| What | Where | Schedule | Touches |
|---|---|---|---|
| `scripts/intertool_stock_sync.php` | prod crontab (www-data) | :20 at 6, 9, 11, 13, 15, 17, 19 | `quantity` only: upc in feed CSV -> 100, not in feed -> 0. Feed `http://10.100.0.124:8001/feeds/2_intertool.csv` lists in-stock items only. Aborts if the feed has < 2000 rows. Log: `scripts/intertool_stock_sync.log` |
| DMPRO profile `intertool-28112025` | prod crontab, `odmpro_update_csv_link` | :50 at 5, 8, 10, 12, 14, 16, 18 (DB time is UTC, rows show :52 two hours earlier) | matches `upc = INT-<vendorCode>` and writes price and quantity (seen 2026-11-27) |

Nothing syncs **new products**, **names** or **specials**.

Because DMPRO writes the feed price and stock into whatever card holds the upc, a recycled code
silently turns an old card into a different product. 2026-11-27: Intertool gave RT-1016, RT-1017
and RT-1018 to glue sticks, and our three glue-gun cards got stick prices and stock 100. Fixed
2026-11-30 by unhooking them and restoring the gun price from the backups (journals and full dumps
in `save/intertool_rt_20261130/` on both sites). The name similarity check did not catch it, since
the gun names contain the words "glue" and "sticks"; compare the product type word instead.

Dev runs no supplier crons at
all, so dev always drifts; it is realigned from prod (step 9), never from the feed directly.

## 2. Data model and conventions

- Link to the supplier: `oc_product.upc = 'INT-' . <vendorCode>` (vendorCode == sku == model in the feed).
- `1INT-...` or `1-INT-...` = deliberately unhooked by the shop. No sync touches it. Never recreate
  such a product as new; retire cards the same way (`unhook`), never delete them.
- Price is stored in USD: `price = feed UAH / 45`. The storefront multiplies back by the oc_currency rate.
- `quantity` = 100 when `available="true"`, otherwise 0. `stock_status_id` 5, `subtract` 0, `manufacturer_id` 92.
- Name: `<feed name> INTERTOOL <sku>`, or `<feed name> <sku>` for the `NONAME (INTERTOOL)` brand.
- Languages: uk = 3, ru = 2. The ru storefront is the site root, `/ru/x` 301s to `/x`.
- Attributes (since 2026-12-19 through `scripts/lib/attr_common.php`, the same code as the rebuild script
  `blog_audit_w2/cards/intertool/rebuild_int.php`): RU/UA params paired by position, attribute found by its RU+UK name
  pair or created with both names, values without `<br>`/markup, wrong-language supplier texts fixed from
  `scripts/attr_text_fix.tsv`, rows in both languages through oc(); apply refuses a row with one language missing.
  After apply, `rebuild_int.php <config> <params.json> <dir> --only=<new ids>` must report `unchanged` for all of them.
  Units (`scripts/lib/attr_units.php`, `attr_unit_fold()` with the card category): a feed pair with a wrong unit
  ("Рабочее давление" + "°С", "Материал" + "град") is renamed by `scripts/attr_pair_alias.tsv`; a unit-less param
  goes to its unit sibling when the value carries the unit ("12 месяцев", "от -20 до +50 °С"), a plain number by
  `scripts/attr_plain_rules.tsv` (attribute + category: "Размер" 17 in "Ключи" -> mm, shoe and glove sizes stay).
  A new wrong-unit pair from the feed: add a row to attr_pair_alias.tsv, not a new attribute.
- Attributes: group 8, unit folded into the name as "<name>, <unit>" (weight in kg becomes "<weight>, kg" in the shop language). Attribute ids differ between the two
  DBs, so they are resolved by name per DB.
- Special: `round(price * 0.9, 2)` for customer groups 1 and 2, `product_special_group_id` 18
  (Intertool>500), `timer` 0, shared `date_end` read from prod (2026-12-01 at the last run; agree a new
  date when it passes). Other groups: 14 Intertool-TOP, 19 VIROK>500, 20 JET-5%.
- SEO keyword: seo_url_generator translit (`html/system/library/seo_url_generator/translit/`).
  The uk and ru keyword of one product may be identical. **Never change the URL of an existing
  product** (SEO).
- Images: `image/catalog/product/intertool/<supplier path>`, `+` in file names replaced by `-`.
  Description images are localised to `image/catalog/desc/INTERTOOL/`; `<style>` is stripped.
- Internal `sku`: next number after the highest purely numeric sku below 100000 (the admin form
  uses the same rule since 2026-11-20).
- New products take a fresh `product_id` block that is free on **both** DBs, so dev and prod ids
  stay identical. Used so far: 7810100..7810349 (Aug 2026), 7812001..7812090 (Nov 2026).

## 3. Feeds and sources

- XML feeds, natively bilingual, never machine-translate them:
  - `https://s3.intertool.ua/b2c/files/clients/xml/ua/stock/xml_output.xml`
  - `https://s3.intertool.ua/b2c/files/clients/xml/ru/stock/xml_output.xml`
  Both carry the same SKUs; `<param>` lines up by position across the two files.
- intertool.ua pages hold the same descriptions as the feed. intertoolglobal.com has English names
  and specs only.
- Descriptions are **copied from the supplier, never written by us**. Translate only when one
  language is missing on the supplier side (2026-11-20: WT-9207 ru description from ua), and
  mark it in the overrides. If neither feed nor intertool.ua has a description, import without
  one... superseded 2026-12-19 (owner: "resolve everything yourself"): when the supplier has no text, write the UK
  description from the supplier's own sources (intertool.ua spec table, the PDF manual linked on the product page,
  `s3.intertool.ua/b2c/files/products_instructions/intertool-<code>-manual.pdf`), facts only, and translate it to RU
  through AI Studio; record the source in overrides `description_source`. No managers' list.
  Product pages: `https://intertool.ua/catalog/?query=<code>` gives the catalogue URL. A name_ru override is the
  feed form (the script appends " INTERTOOL <code>" itself).

## 4. Before you start

1. Prod writes need Vadym's explicit go for this run. Dev first, prod second.
2. Make a run directory: `save/intertool_YYYYMMDD/` in the dev repo (`$J` below).
3. Full dumps of both DBs before any write, kept next to the run:
   ```
   mariadb-dump --defaults-extra-file=<dev.cnf>  --single-transaction --routines ls        | gzip > save/ls_full_YYYYMMDD_before_intertool.sql.gz
   mariadb-dump --defaults-extra-file=<prod.cnf> --single-transaction --routines radioshop | gzip > /var/www/radio-shop.com.ua/save/radioshop_full_YYYYMMDD_before_intertool.sql.gz
   ```
   Check that each file is non-empty and ends with `-- Dump completed`. Older history is on the
   Storage Box: `/mnt/storage/backup/radio-shop.com.ua/{daily,monthly}/`.
4. Download both XML feeds into `$J/feed_ua.xml` and `$J/feed_ru.xml` and keep them with the run.

## 5. Check: feed vs prod vs dev

Compare the feed with each DB and put the result into an xlsx for Vadym (2026-11-20:
`save/reports/intertool_check_20261120.xlsx`, sheet names in Ukrainian). Metrics, per site:

| # | Metric | How |
|---|---|---|
| 1 | Unique SKUs in feed (in stock) | vendorCode, `available="true"` |
| 2 | Hooked products | `upc LIKE 'INT-%'` |
| 3 | Stock differs from feed | feed available vs `quantity > 0` |
| 4 | Price differs from feed | `ABS(price*45 - feed price) >= 0.5` |
| 5 | Duplicate hook (2 cards, 1 upc) | `GROUP BY upc HAVING COUNT(*) > 1` |
| 6 | In feed, only an unhooked card on site | `upc IN ('1INT-x','1-INT-x')` and no `INT-x` |
| 7 | Not on site at all (new) | no `INT-x`, `1INT-x`, `1-INT-x` on **either** DB |
| 8 | Hooked but gone from feed, and of those with stock > 0 | |
| 9 | Possibly recycled code | `similar_text` of site name vs feed name; review everything under ~40 %. Real duplicates scored 78 %+, a known recycled code 67 % |
| 10 | Empty or placeholder names | name is empty or only `INTERTOOL <sku>` |

The comparison tool of the last run lived in a session scratchpad and is not in the repo. If this
playbook gets used again, turn it into `scripts/intertool_check.php` first (read-only, both DBs,
xlsx out).

## 6. Decisions to get from Vadym

Ask once, with numbers from the check. Defaults from 2026-11-20:

| Question | 2026-11-20 answer |
|---|---|
| product_id block for new products | yes, next free block |
| Products gone from the feed | stay on site, out of stock (no disabling, no deletion) |
| Duplicate hook | unhook the older card (`unhook`) |
| In feed but only an unhooked card | list for managers, do not rehook automatically |
| Empty names | restore from the feed (`restore-names`) |
| Special date_end for new products | same as prod |
| Feed errors (Russian text in the ua name, wrong category vote) | fix via overrides, keep URLs |
| Recycled codes | list for managers |
| Site price above feed | leave alone (director's decision, Aug 2026) |

## 7. Build the new products (no DB writes)

1. Prepare `$J/overrides.json` for products that need a manual fix. Keys per SKU:
   `category_id`, `name_uk`, `name_ru`, `description_uk`, `description_ru`, `note`.
   ```json
   {"AT-4011": {"category_id": 256, "note": "vote pointed to socket heads"},
    "HT-7080": {"name_uk": "...", "note": "supplier ua name is Russian"}}
   ```
2. Build against the dev site root (images go there):
   ```
   $PHP scripts/intertool_import_new.php build --ua=$J/feed_ua.xml --ru=$J/feed_ru.xml \
     --prod-config=/var/www/radio-shop.com.ua/html/config.php \
     --dev-config=/var/www/ls.radio-shop.com.ua/html/config.php \
     --root=/var/www/ls.radio-shop.com.ua/html --out=$J --overrides=$J/overrides.json --id-start=<block start>
   ```
3. Review `$J/preview.csv` and the warnings: `category: weak vote` (under 70 %), products
   without images, attributes or description, skipped SKUs. Fix via overrides and rebuild.
4. Turn the preview into the xlsx for Vadym (2026-11-20: `save/reports/intertool_import_preview_20261120.xlsx`)
   and wait for the go.

## 8. Apply: dev, then prod

Every write command takes `--dry-run`; run it first and read the **full** output (do not filter
it through grep, a rollback can look like success).

Dev:
```
$PHP scripts/intertool_import_new.php apply --config=/var/www/ls.radio-shop.com.ua/html/config.php \
  --payload=$J/payload.json --journal=$J/journal_dev_import.json
```
Check a few new cards on dev (`curl -k https://ls.radio-shop.com.ua:4443/...`, uk and ru URL).

Prod, after the go:
```
$PHP scripts/intertool_import_new.php sync-files --manifest=$J/files.json \
  --from=/var/www/ls.radio-shop.com.ua/html --to=/var/www/radio-shop.com.ua/html
cp $J/payload.json $J/payload_prod.json
$PHP scripts/intertool_import_new.php apply --config=/var/www/radio-shop.com.ua/html/config.php \
  --payload=$J/payload_prod.json --journal=$J/journal_prod_import.json --assign-sku
```
`--assign-sku` takes the sku from the prod DB at apply time and writes
`payload_prod.json.applied.json`. `sync-files` refuses to overwrite a different existing file.

Small fixes on existing cards, both DBs, each with its own journal:
```
$PHP scripts/intertool_import_new.php restore-names --config=<config.php> --data=$J/names.json --journal=$J/journal_<env>_names.json
$PHP scripts/intertool_import_new.php unhook --config=<config.php> --product-id=<id> --expect-upc=INT-<sku> --journal=$J/journal_<env>_unhook.json
```

### Recycled codes (the supplier gave an old code to a different product)

Done 2026-11-30 for RT-1016, RT-1017, RT-1018 (glue guns -> glue sticks); run data in
`save/intertool_rt_20261130/` on both sites.

1. Unhook the old card on both DBs (upc `1INT-<code>`, quantity 0). If DMPRO already wrote the
   new product's price into it, restore the old price from the Storage Box dumps.
2. Build only the affected codes; `--recycled` must also be in `--only`:
   ```
   $PHP scripts/intertool_import_new.php build ... --only=RT-1016,RT-1017 --recycled=RT-1016,RT-1017
   ```
   Build fails if a recycled code still has a hooked card or has no unhooked card on either DB,
   and re-downloads the photo instead of trusting a file already on disk.
3. `apply` needs the same `--recycled` list; without it the unhooked card blocks the insert.
4. The old card keeps its URL, name and order history; the new card gets its own URL.

If the supplier has no description for a new code but has one for a twin code (same product
line, only colour/length/pack differ), the 2026-11-30 decision was: take the twin's supplier text,
drop images and the Dupont sentence, change only the parameter sentence, each replacement checked
to match exactly once (`save/intertool_rt_20261130/make_desc.php`, donor pages saved next to it).
Put such cards on the managers' list and replace the text once the supplier publishes its own.

### Cards without sku / ru description (fixed 2026-12-03)

An import on 2026-03-31 created 34 cards (7807698..7807731) with no sku, no ru description, no
manufacturer and no specials. The admin product list only shows products that have a description
in the admin language (ru), so managers could not find them while the uk storefront sold them.
Five of them had an older twin under the same code (GS-0004, WT-0323, DT-1156, DT-1175, GS-0012).

Fixed on both DBs with `scripts/intertool_fix_nosku.php` (build / translate / check-translation /
apply / rollback), run data, journals and payload in `save/intertool_nosku_20261203/`, full dumps
`save/ls_full_20261203_before_intertool_nosku.sql.gz` and
`/var/www/radio-shop.com.ua/save/radioshop_full_20261203_before_intertool_nosku.sql.gz`.
Decisions (Vadym): keep the new card; it takes the twin's sku, the twin gets status 0, upc
`1INT-<code>`, sku `1<sku>`, its keywords become 301 redirects (a sound ru keyword of the twin
moves to the card instead). Names get the "INTERTOOL <code>" tail in both languages. ru texts come
from the ru feed; BX-1005..1010 are gone from the feed and got a Gemini translation of the site uk
text, checked mechanically (tags, numbers, no uk letters) and read by hand.

To find such cards again: `status=1 AND TRIM(sku)='' AND upc LIKE 'INT-%'` with no
`language_id=2` row in `oc_product_description`.

Gemini returns long HTML JSON-escaped twice (`<\/p>`, literal `\n`); the translate command decodes
that layer. Always run `check-translation` before building.

## 9. Align dev from prod

Copies upc, sku, quantity, price, status, stock_status_id and all specials of the prod INT group
to dev by product_id. The direction is fixed in code (radioshop -> ls).
```
$PHP scripts/intertool_align_dev_from_prod.php --source-config=/var/www/radio-shop.com.ua/html/config.php \
  --target-config=/var/www/ls.radio-shop.com.ua/html/config.php --journal=$J/journal_dev_align.json
```

## 10. Verify

1. Re-run the check (section 5). Expected on both sites: new 0, stock differs 0, duplicate hook 0;
   price differs only where Vadym decided to keep the site price.
2. New products identical on dev and prod row by row (product, description, seo_url, category,
   images, attributes, specials).
3. Real page fetch on prod: from this server use plain 443 (`https://radio-shop.com.ua/...`),
   dev uses 4443. Check uk and ru page, price, special, images.
4. Caches. Prod LSCache purges the tags "Product, Category" on every admin product save, so one
   save of any product in the admin refreshes category listings. Dev LSCache: `rm -rf` of the
   affected entries under `cache/` (HTTP PURGE does not work there).
5. Specials of a product saved in the admin keep their group and timer. If they come back as
   group 0 / timer 0, the Bulk Specials Editor OCMOD insert is missing; see
   `storage/logs/ocmod.log` for "OPERATIONS ABORTED".

## 11. Report

No managers' list (owner 2026-12-19): every open item is resolved during the run. Older text below kept for history.

Short, in correct Ukrainian, no developer terms. What changed (counts), then what managers must
do with the attached xlsx: unhooked cards still sold by the supplier, possibly recycled codes,
products without a description. Example: the 2026-11-20 summary in the session log.

## 12. Rollback

- New products: `$PHP scripts/intertool_import_new.php rollback --config=<config.php> --journal=$J/journal_<env>_import.json`
  deletes exactly what `apply` inserted. Image files are left on disk.
- restore-names, unhook, align: the journal holds the before values; restore them with a guarded
  script (check the current value equals the after value first).
- Last resort: the full dumps from step 4.3, or the Storage Box dumps. Pull only the needed rows,
  never load a whole dump over a live DB.

## 13. Pitfalls seen so far

- The supplier recycles article codes (HT-1601: cross wrench, later telescopic). Two records under
  one upc are not automatically duplicates; compare names.
- The supplier ua feed sometimes carries Russian names (HT-7080, HT-7082, HT-7083).
- `date_modified` is bumped by crons; it proves nothing about who changed a product.
- `storage/modification/` (OCMOD cache) is in git. A Refresh is safe since 2026-11-20, but any
  hand edit of the cache must also go into the base file or the module XML.
- Do not copy module XML or whole tables between dev and prod; the sites differ on purpose.
- Test data never contains the word "Claude"; use the neutral word TEST in the shop language.
