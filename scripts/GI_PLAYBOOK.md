# Playbook: mass update of Grand Instrument products (upc `GI-`)

One run of `scripts/gi_enrich` creates the new products and fills the content of new and existing cards (2026-12-22; it replaced
`gi_import_new.php`, `gi_fix_existing.php` and `gi_attr_uk.php`, which stay in the git history). Earlier runs: `save/gi_20261120/`
(2033 new products, the old scripts), `save/gi_struct_20261221/` (content of all 6368 cards, STATE.md with decisions and traps).

## 1. What runs by itself and what needs this playbook

| Task | How | Action needed |
|---|---|---|
| Price, stock, cost of existing cards | prod cron `toptul-23062026` at minute 20 of 08/12/16/20 h, DMPRO profile `Toptul-parsing-23062026`, matches `upc = 'GI-' . sku` | none, check it works (step 2) |
| New products and the content of all GI cards | this playbook, steps 3-9 (`scripts/gi_enrich`) | periodic, when in-stock items are missing on the site |
| Manufacturer of an existing card differs from the supplier page | reported by build.py (`review.tsv`, "manufacturer") | change only after Vadym's go |
| Dev (`ls`) prices and stock | `scripts/gi_align_dev_from_prod.php` | after every prod change, dev runs no supplier crons |

## 2. Sources and which one is right

- Prom feed (content: names RU/UK, descriptions, pictures, params, categories): `toptul.online/products_feed.xml?hash_tag=...`.
  The full URL with the hash is in the stale ls DMPRO profiles `Grand_*`. The feed has all ~6900 offers, in stock or not.
- Parser CSV (price UAH, stock, purchase): `http://10.100.0.124:8001/feeds/5_toptul.csv`, `sku;price;stock;purchase;vat`, in-stock items only,
  refreshed ~08:30. The cron uses it: price = CSV price / 45 (USD), quantity = stock, cost_price = purchase.
- Brand truth: the supplier site `https://grandinstrument.ua/ua/<article slug>/`, block `Виробник: <a href=".../vendors/<slug>/">`
  plus `"sku" content="..."`. Product URLs come from its sitemap (products-1..5.xml).
  The feed `<vendor>` is wrong for many items (PeakMeter -> Protester, "Dalnoboishchik" -> Standart, empty -> Україна).
  Vendor slug `sng` is the brand "Україна".
- Prod DB `radioshop` is the truth for the site. Dev `ls` follows prod, never the other way.

## 3. Hard rules

1. Add only brands that are on `grandinstrument.ua/ua/vendors/` AND already have GI cards on the site.
   Every product must be confirmed on the supplier site by its exact article. Never add the feed's no-brand value, an empty vendor or an unconfirmed brand.
2. No special price for new products.
3. All CLI scripts with `/usr/local/lsws/lsphp74/bin/php` (php 8.3 silently fails on thumbnails).
4. Prod writes only after an explicit go from Vadym for this run; staging first, prod second.
5. Prod time window: not between HH:15 and HH:30 at 08/12/16/20 h (the cron starts at HH:20).
6. Full dump of the target DB before the first write on it.
7. Never overwrite a different existing image file; every script logs what it created.

## 4. Steps

Set once per run (date of the run):
```
cd /var/www/ls.radio-shop.com.ua
PHP=/usr/local/lsws/lsphp74/bin/php; G=scripts/gi_enrich
W=save/gi_YYYYMMDD; mkdir -p $W/gi/src $W/toptul
P=/var/www/radio-shop.com.ua/html/config.php     # prod config
export GI_ROUTES=direct,PROXY,PROXY1,PROXY6,PROXY8,PROXY9,RPROXY_UA   # grandinstrument.ua answers only Ukrainian exits
```

### Step 1. Freeze the inputs
Download once into `$W/gi/src/`: the feed (`toptul_feed.xml`, URL with the hash in the ls DMPRO profiles `Grand_*`, ~40 MB) and the CSV
(`5_toptul.csv`); the sitemap product URLs of grandinstrument.ua (products-1..5.xml) into `$W/gi/urls_all.txt`. Every later step reads
these files, so ls and prod get the same snapshot. Dump of the existing GI cards of ls (texts, attributes, photos; the base for the
three-way check and the rollback): `$PHP scripts/yato_enrich/dump.php html/config.php $W/dump_ls_0.json <GI manufacturer ids> <extra ids>`
and `images_ls_0.json`, see save/gi_struct_20261221/STATE.md for the exact commands; `$PHP $G/attr_names.php html/config.php $W/attr_names.json`.

### Step 2. Check the cron before touching anything
Count GI cards with `date_modified` today and compare prices with the fresh CSV (`price = CSV/45`).
Reference: `save/gi_20261120/discovery/croncheck.php`. If the cron is broken, fix that first: new cards would not be updated either.

### Step 3. New products (read-only)
```
$PHP $G/new.php candidates --work=$W --feed=$W/gi/src/toptul_feed.xml --csv=$W/gi/src/5_toptul.csv --prod-config=$P --dev-config=html/config.php \
  [--categories=$W/category_map.json]
```
Candidates = feed articles in today's CSV that are on no card of prod or ls (look-alike letters folded, also not an article of another
product, not inside another GI code). Out: `new.json` (product_id and sku above the maximum of both DBs, price = CSV/45, stock, cost,
category, feed names, SEO keywords, meta), `dump_new.json` (the same cards in the dump format), `new_skipped.tsv`, `new_category_todo.tsv`.
Category: the approved map `{feed category name: category_id}` first, else the vote of existing GI cards (>= 70 %). A product that
falls into no existing category is not imported (Vadym 2026-12-23); `new_category_todo.tsv` only lists them, no question to him.
The brand is checked in step 5 on the supplier page: `brands.tsv` (vendor slug -> manufacturer), only brands that already have GI cards.

### Step 4. Facts (supplier site, feed, toptul.com)
```
python3 $G/match.py $W/dump_ls_0.json,$W/dump_new.json $W/gi/urls_all.txt $W/gi/match.json
python3 $G/fetch_gi.py $W/gi/match.json $W/gi/pages 2          # RU+UK pages, full characteristics and kit through the site's AJAX; restartable
python3 $G/parse_gi.py $W/gi/match.json $W/gi/pages $W/gi/gi_facts.json
python3 $G/parse_feed.py $W/gi/src/toptul_feed.xml $W/gi/feed.json
python3 $G/fetch_urls.py <toptul.com urls> $W/toptul/pages 2; python3 $G/parse_toptul.py $W/toptul/pages $W/toptul/toptul.json
python3 $G/fetch_img.py <site photo urls> $W/gi/img_site 2; python3 $G/fetch_img.py <feed picture urls> $W/gi/img_feed 2; (toptul.com: $W/toptul/img)
python3 $G/facts.py $W                                           # facts.json: old + new cards; page_check.tsv rejects pages of another article
```

### Step 5. Cards, texts, content (no DB writes)
```
python3 $G/build.py $W $W/out          # attributes, kit, purpose, gallery, series; review.tsv; new products without a supplier page
                                        # or of an unknown brand are not created ("new product not created")
python3 $G/jobs.py $W $W/out save/gi_struct_20261221/all3/texts.json    # jobs only for series without a text (one LLM run per text)
# texts: Sonnet agents by agent_task.md + prompt.md (jobs_txt.py), answers merged by fix_texts.py (manual.tsv), checked by
# check_texts.py and match_check.py, then read by hand; translations of names and values through AI Studio (old_uk.tsv, uk_names.tsv)
python3 $G/content.py $W $W/out html/image    # texts + "Назначение"/"Комплектация" blocks, photos as JPEG in catalog/product/Toptul/gi/;
                                               # a new product: first photo = main one, "create" from new.json
```
Rules of build.py: supplier rows first; old attributes stay unless a supplier row carries the same fact (syn.tsv, same name, same
numbers); "name: value" lines of the old texts (one line, "Name:" + value on the next line, tables, inline lists) become attributes
unless covered, a selling line (SELL, rename.tsv "-") or a name rule (name_rules.tsv); RU and UK lines pair by an order-keeping match,
lines without a UK pair take old_uk.tsv; car brand lines go to "Марки автомобилей"; uk_fix.tsv corrects wrong UK of the sources.

### Step 6. Staging (`ls`)
```
$PHP $G/gi_enrich.php plan --config=html/config.php --save=$W/out      # read only: plan_ls.json; checks new ids, sku, upc, keywords, category, manufacturer
$PHP $G/gi_enrich.php apply --config=html/config.php --save=$W/out --dry-run   # writes, reads back, rolls back
$PHP $G/gi_enrich.php apply --config=html/config.php --save=$W/out     # one transaction, journal before_ls_<time>.json
$PHP $G/gi_enrich.php plan ...                                         # again: must be empty
$PHP $G/now_state.php html/config.php $W/now_ls.json; python3 $G/lost_text.py $W/facts.json $W/now_ls.json $W/lost_ls.tsv   # "LOST" rows
$PHP $G/lost_check.php html/config.php $W $W/out                       # old attribute rows
python3 scripts/kit_to_desc/purge.py cache <ids.json> delete; python3 scripts/kit_to_desc/live_check.py ...   # Accept: text/html
```
A new attribute name is created only when it lands on 3+ cards; rarer rows go to "Дополнительные характеристики" (664).
New products: after the staging write ask Vadym for links RU/UK and his yes before prod.

### Step 7. Prod (`radioshop`), only after the go
Outside HH:15-HH:30 at 08/12/16/20 h. `$PHP $G/drift.php $P <dump_prod_0.json> <out>` (cards changed on prod since the dump are left out),
dump of the touched tables, photos copied to the prod root without overwriting (log of the created files), then plan / apply / replan
with `--config=$P` on a content.json made for prod (attributes by name pairs: `del_pairs`, see save/gi_struct_20261221/STATE.md).
Ask Vadym to save one product in the prod admin (LSCache tags), check new pages, listings and search.
SalesDrive: `$PHP scripts/salesdrive_push.php --no-price` for the touched cards. After the next cron run, check `price = CSV/45` of the new products.

### Step 8. Align dev with prod
```
$PHP scripts/gi_align_dev_from_prod.php --source-config=$P --target-config=html/config.php --journal=$W/align_dev_journal.json [--dry-run]
```
Copies upc, sku, quantity, price, cost_price, status, stock_status_id, manufacturer_id (and specials) for every prod `GI-%` card that exists on dev.

### Step 9. Rollback
`$PHP $G/gi_enrich.php rollback --config=<cfg> --journal=$W/out/before_<db>_<time>.json` puts texts, attributes and photo rows back
and deletes the products the run created (with their SEO URLs); then delete the photo files of the created-files log.
Last resort: the table dump taken before the run.

## 5. Look-alike duplicates (old cards with Cyrillic letters in the upc)
If an old card carries a broken upc and a live card with the correct upc exists, do not merge them: disable the old card and move its
seo keywords to `oc_seo_url_generator_redirects` (301 to the live card), see `scripts/gi_twins_redirect.php` (pairs are hard-coded, one-off).
The redirect table is read only when the keyword is absent from `oc_seo_url`. If no live twin exists, fix the upc instead
(after Vadym's go; `gi_fix_existing.php` of the git history did that for codes present in the CSV).

## 6. Known traps
- Supplier vendor in the feed is unreliable: always use the supplier site.
- Some feed names lack the article or carry look-alike letters; reported by the build, not changed.
- After replacing image files on disk, pages in LSCache still point to the old result; purge by product tags and scan for leftovers
  (`$PHP scripts/lscache_scan.php <cache dir> '<needle>'`, entries are gzip-compressed).
- "<85%" in a value is taken for a tag by the DB write (empty value): build.py writes "< 85%".
- The old UK texts are machine translations ("Дозвіл детектора"): uk_fix.tsv; an attribute created with a wrong UK name is renamed
  with `attr_rename.php` (journal), never duplicated.
- The 2024 GI batch also had WebP pictures under `.jpg` names (54 files, converted 2026-11-21). After any image work, check that every
  file referenced by `oc_product.image` / `oc_product_image` is jpeg, png or gif.
- Many broken image URLs in admin can trigger the anti-flood ban on the front proxy 10.100.0.91 (blank 403 for that IP).
- Dev `ls` cannot receive supplier crons; without step 8 its GI prices drift within a day.

## 7. Lessons of the 2026-12-22 run
- The first content run read only "Name: value" on one line: parameters written as "Name:" + value on the next line and inline lists
  were dropped from the texts and never written (812 + 36 rows on ls, restored the same day). lost_text.py is now part of step 6.
- The main photo of an existing card stays; uploads of 2021 on grandinstrument.ua carry a watermark and are skipped.
- eopt is not a GI source (HOEGERT only); the toptul.online feed serves every GI brand.
- One LLM run per text: jobs.py skips series that have a text, a new product of a known series takes the series text.
