# Playbook: update of HOEGERT products from the eopt feed (upc `BOC-<EAN>`)

Based on the 2026-11-21/23 run (32 re-hooked clothing sizes, 9 re-coded EANs, 3 unhooked, 31 new products).
Working files of that run: `save/hoegert_20261121/` (PLAN.md with facts, decisions and run log, inputs, payloads, journals).

## 1. What runs by itself and what needs this playbook

| Task | How | Action needed |
|---|---|---|
| Price and stock of existing cards | prod cron token `22052026` at :10 of 7/11/15/19 h, DMPRO profile `Hoegert-parsing-13022026` (only_update_data), reads `http://10.100.0.124:8001/feeds/6_hoegert.csv`, matches `upc = 'BOC-' . sku` | none; check it works (step 2) |
| Wrong supplier link (rotated sizes, re-coded EAN) | `scripts/hoegert_fix_existing.php` | every run, before the import |
| New products | `scripts/hoegert_import_new.php` | periodic |
| Dev (`ls`) prices and stock | `scripts/hoegert_align_dev_from_prod.php` | after every prod change; dev runs no supplier crons |

## 2. Sources

- Feed (content, uk only): `https://eopt.ua/eopt-cc7ba726731effab410b2d46aed1da7f.xml` (the URL rotates; the ones in the old
  ls DMPRO profiles `Hoegert-UA` / `HOEGERT-price` are 404). `<sku>` = EAN, `<code>` = article (in the name in brackets),
  `<base_price>` UAH, one `<image>`, `<param>` uk. No category per offer. eopt.ua is a sister site of the same company.
- ru text and category: the product page `https://eopt.ua/ru/products/<slug>`: h1, `#description .tab_product_pad_top`,
  `#features ul.features_tab li` (other order than the feed, extra lines), breadcrumbs (often empty for new items).
  Request with gzip. Items without a feed picture usually have no content on eopt at all.
- Parser CSV (`sku;price;stock;purchase;vat`, in-stock only) = what the cron writes: price = CSV/45, quantity = stock,
  quantity 0 when the EAN is absent.
- Prod DB `radioshop` is the truth. Dev follows prod.

## 3. Hard rules

1. All CLI with `/usr/local/lsws/lsphp74/bin/php`.
2. Prod writes only after an explicit go from Vadym for this run; dev first.
3. Prod window: not between HH:05 and HH:20 at 7/11/15/19 (cron at HH:10).
4. Full dump of the target DB before the first write on it. `--dry-run` first, read the full output.
5. Never change the URL or name of an existing card; fix the link (upc) instead.
6. Retire a link with the `1` prefix (`1BOC-<EAN>`), never delete cards.
7. No special price for new products. New cards without a photo or a description are imported disabled.

## 4. Steps

```
cd /var/www/ls.radio-shop.com.ua
PHP=/usr/local/lsws/lsphp74/bin/php
D=save/hoegert_YYYYMMDD; mkdir -p $D/src
P=/var/www/radio-shop.com.ua/html/config.php
```

### Step 1. Freeze inputs
Download the feed to `$D/src/eopt_feed.xml` and the CSV to `$D/src/6_hoegert.csv`; every later step reads these files.

### Step 2. Check the cron
Prod HOEGERT cards with `date_modified` today, and `price*45` vs CSV (differences under 2 UAH are rounding).

### Step 3. Fix links, build per DB (read-only)
```
$PHP scripts/hoegert_fix_existing.php build --config=$P --feed=$D/src/eopt_feed.xml --csv=$D/src/6_hoegert.csv \
  --out=$D/fix_data_prod.json [--unhook=<product_id,...>]
```
Kinds: `rehook` (the card name says article A, the feed gives A one EAN, the card holds another one: rotated sizes),
`ean_changed` (the card's EAN left the feed, its article is there under one free EAN), `hook` (upc is a bare article),
`unhook` (listed ids get `1BOC-`). The build refuses a final state with one EAN on two cards; a `hook` whose EAN another card
already holds is reported as a duplicate card (2026-11: 7808817/7809078/7809079 on prod). Review the list and the report.

### Step 4. New products build (no DB writes, images into the dev root)
```
$PHP scripts/hoegert_import_new.php build --feed=$D/src/eopt_feed.xml --csv=$D/src/6_hoegert.csv --prod-config=$P \
  --dev-config=html/config.php --root=html --out=$D/build1 --overrides=$D/overrides.json \
  --fix-data=$D/fix_data_prod.json[,$D/fix_data_ls.json] --id-start=<block free on both DBs>
$PHP scripts/hoegert_import_new.php translate --todo=$D/build1/translate_todo.json --overrides=$D/overrides.json
# AI Studio (tools/aistudio_translate.py); read every printed pair, fix overrides.json where AI Studio is wrong,
# rebuild after translate; translate_todo.json must end empty
```
Attributes (since 2026-12-19, `scripts/lib/attr_common.php`): the eopt uk and ru pages list the same features in the same
order, so the ru name/value comes from the ru page at the position of the uk name, multi-value features are taken in full
from the pages (the feed keeps only the first value). Attribute = existing pair, uk name, ru name or loose uk name
(flagged in preview), else new with both names. A feed name variant of an existing attribute goes to overrides as
`"attr_rename": {"<feed uk name>": "<existing uk name>"}`. Apply refuses rows without one language or with
wrong-language letters. Names are imported exactly as the feed gives them: the word between HOEGERT and (code) is part
of the name ("HOEGERT 50", "HOEGERT Ліхтарі", "HOEGERT 1/4\"").
Units: `attr_unit_fold()` (`scripts/lib/attr_units.php`) with the product category, the same rules as INTERTOOL
(`scripts/attr_pair_alias.tsv`, `scripts/attr_plain_rules.tsv`, see INTERTOOL_PLAYBOOK.md).
`--fix-data` makes the build count fixes that are not applied yet on a DB (otherwise released EANs look taken).
Review `preview.csv`: category source (`override`, `sibling`, `vote <prefix> n/m`), flags, ru names. Wrong votes go to
`overrides.json` as `{"<EAN>": {"category_id": N, "note": "..."}}`. Check `files.json` paths are jpeg/png/gif only.

### Step 5. Dev (`ls`)
```
mysqldump ... ls | gzip > save/ls_full_YYYYMMDD_before_hoegert.sql.gz
$PHP scripts/hoegert_fix_existing.php build --config=html/config.php ... --out=$D/fix_data_ls.json [--unhook=...]
$PHP scripts/hoegert_fix_existing.php apply --config=html/config.php --data=$D/fix_data_ls.json --journal=$D/fix_journal_ls.json [--dry-run]
# repeat build/apply (fix2_..., fix3_...) until build reports no changes
$PHP scripts/hoegert_import_new.php apply --config=html/config.php --payload=$D/build1/payload.json --journal=$D/import_journal_ls.json [--dry-run]
rm -rf /var/www/ls.radio-shop.com.ua/cache/*
lsphp74 scripts/blog_audit_w2/cards/attrs_other/merge_split.php html/config.php $D/checks --upc=BOC-%   # expect pairs 0
lsphp74 scripts/blog_audit_w2/cards/attrs_other/mixed.php html/config.php | grep -c .                 # expect 0
```
Verify on `https://ls.radio-shop.com.ua:4443/` (uk under `/uk/`, ru at the root): product pages, search by article, category.
Do NOT run the align script before prod is fixed: it copies prod upc back.

### Step 6. Prod, after the go
```
mysqldump ... radioshop | gzip > $D/radioshop_full_YYYYMMDD_before_hoegert.sql.gz
$PHP scripts/hoegert_import_new.php sync-files --manifest=$D/build1/files.json --from=html --to=/var/www/radio-shop.com.ua/html --created-log=$D/prod_files_created.log [--dry-run]
$PHP scripts/hoegert_fix_existing.php apply --config=$P --data=$D/fix_data_prod.json --journal=$D/fix_journal_prod.json [--dry-run]
# rebuild + apply the next pass until build reports no changes
cp $D/build1/payload.json $D/build1/payload_prod.json
$PHP scripts/hoegert_import_new.php apply --config=$P --payload=$D/build1/payload_prod.json --journal=$D/import_journal_prod.json --assign-sku [--dry-run]
```
Then one admin save of any product on prod (LSCache purges the Product/Category tags). Pages of a card that was disabled
(retired duplicate) may stay cached after that save: find the entry with
`find /var/www/radio-shop.com.ua/cache -type f -print0 | xargs -0 /bin/grep -a -l '<old keyword>'`, check its tag line
(`P_<product_id>`) and delete only that file. After the next cron run check the
re-hooked and new cards (`date_modified` today, `price = CSV/45`).

### Step 7. Align dev with prod
```
$PHP scripts/hoegert_align_dev_from_prod.php --source-config=$P --target-config=html/config.php --journal=$D/align_dev_journal.json [--dry-run]
```
Copies upc, sku, quantity, price, cost_price, status, stock_status_id, manufacturer_id by product_id (also the prod sku of
the new cards).

### Step 8. Rollback (reverse order)
```
$PHP scripts/hoegert_import_new.php rollback --config=<cfg> --journal=$D/import_journal_<db>.json
$PHP scripts/hoegert_import_new.php remove-files --created-log=$D/prod_files_created.log --root=/var/www/radio-shop.com.ua/html
$PHP scripts/hoegert_fix_existing.php rollback --config=<cfg> --journal=$D/fix2_journal_<db>.json
$PHP scripts/hoegert_fix_existing.php rollback --config=<cfg> --journal=$D/fix_journal_<db>.json
```

## 5. Known traps
- Name comparison with the feed: ~1300 cards differ only in wording or the size suffix after HOEGERT, ~90 only in HTML
  entities; that is not an error. The real errors are a different article in the brackets.
- The feed gives one EAN to two codes for some items (`N_HT1P008`, `.HT4C672`, `HT1E402_`, `HT1R444_1`); the card is fine.
- Some existing attributes have typos in the UK name ("Масимальний діаметр ..."): the import matches by the RU name too.
- Some existing group-8 attributes have an empty RU name (Сезон, Стандарт); the import does not change existing attributes.
- Older clothing cards own keywords of other sizes; new cards then get a `-2` keyword. Do not "fix" old URLs.

## 6. Content of all cards: scripts/hoegert (2026-12-22)

One run for new and existing cards (texts RU+UK, all attributes, kit, purpose, photos). Work dir W (e.g. `save/hoegert_struct_20261221`,
see its STATE.md for facts, traps and decisions). Names, prices, stock, codes, URLs and categories are never touched.
```
python3 scripts/hoegert/fetch_api.py $W; python3 scripts/hoegert/fetch_pdf.py $W 8; python3 scripts/hoegert/fetch_img.py $W 8
python3 scripts/hoegert/fetch_eopt.py $W 4 3            # eopt pages, direct + RPROXY* exits
for i in 0 1 2 3; do lsphp74 scripts/hoegert/eopt_facts.php $W $i 4 & done; wait; python3 scripts/hoegert/eopt_join.py $W
python3 scripts/hoegert/shop_facts.py $W; python3 scripts/hoegert/match.py $W; python3 scripts/hoegert/maker_facts.py $W
lsphp74 scripts/yato_enrich/dump.php html/config.php $W/dump_ls_1.json 832      # + cats_ls.json, dict/all_pairs.tsv (see STATE.md)
python3 scripts/hoegert/dict.py $W                       # Polish names/values -> RU/UK (AI Studio answers dict/d*.txt.out.txt, hand fixes dict/fix.tsv)
python3 scripts/hoegert/build.py $W --part=25            # cards.json, series.json, text jobs (series already answered get none)
# texts: one Sonnet agent per 3 job parts, rules scripts/hoegert/rules_text.txt, answers build/texts/part_NN.tsv; read the agents' doubts, fix by hand
python3 scripts/hoegert/photos.py $W html                # main photo in 1800 px, gallery from eopt + maker
python3 scripts/hoegert/content.py $W
lsphp74 scripts/hoegert/hoegert_db.php plan --config=html/config.php --save=$W/build    # then apply; rollback --journal=<before_*.json>
python3 scripts/kit_to_desc/purge.py cache <ids.json> delete; python3 scripts/hoegert/live_check.py $W html/config.php ls.radio-shop.com.ua 4443
```
Rules: kit = eopt kit table first; pack quantity, packaging and care go to the text ("Упаковка", "Уход за изделием"), not attributes;
eopt ranges are series ranges or broken string min/max; attribute names go to the existing pair (canon.py).
eopt pages vs feed (2026-12-22): a page shows the values of the whole product line ("Размер профиля 3 - 8" on a SL 5 x 100 screwdriver,
"Размер 40 - 47" on a size 43 boot); the feed `<param>` of the same offer holds the article's own value. build.py takes the feed value
for a page range (not on sets: there the range is the parts' sizes, the feed keeps the first one; only "Количество позиций в наборе"),
writes 4,8 not 4.8, and lets the maker win over a feed number when our name holds the maker's number (HT6D316 "26": feed 32).
Single screwdrivers (`screwdriver()`): tip, profile size, blade width and length from the maker's name ("Wkrętak płaski 5 x 100 mm",
"PH1/SL5 80 mm", "torx T15"), "Тип"/"Профиль" from the tip (eopt pages give the line's "Крестовые, Шлицевые"), material from the maker
(S2/CrMo/CrV, eopt says "Углеродистая сталь"), "Длина, мм" only as the total length (bigger than the blade).
Merging rows: features of one eopt page merge only as typo twins (same value, names > .92 alike, same digits, same мм/мм²); an old card row
joins the row of its own RU/UK name first, a row of the same value only then, and gives it its site name only when the names match
("(труба)" = "(труба)", never "1-я" / "2-я скорость"); merged old names go to cards.json `alias`, content.py fills text tokens through it.
"Размер измерений" goes when "Система измерений" is there; "Материал стельки" outside clothing is "Материал ложемента"; one pack size in the text.
Check before a write: content.py with DROP_LOG=<file> on the old and the new build, no card may lose a size sentence.
Done 2026-12-22 on ls and prod (save/hoegert_sd_20261222: write_ls = 113 screwdrivers, write_ls2 / write_prod = 1705 / 1817 cards,
journals before_*.json, row dumps *_rows_before.sql.gz, list catalog_list.tsv).
Cards with no source of attributes get rows from scripts/hoegert/attr_add.tsv (article, RU/UK name, RU/UK value; added only when missing).
Name fixes (only on Vadym's order, names are never changed by the import): `lsphp74 scripts/hoegert/name_fix.php fix --config=<cfg> --tsv=scripts/hoegert/name_fix.tsv --journal=<file> [--dry-run]`
(name + meta and SEO fields, fragment must stand once in the name; `rollback --journal=`). Wrong source values by article: scripts/hoegert/attr_fix.tsv.
Cards with one language row get the other one at once (Vadym 2026-12-22): `hoegert_db.php plan` runs `scripts/hoegert/lang_complete.py`
by itself (or run it alone: `--config=<cfg> --dir=<dir> [--dry-run]`): `ru_row_add.php auto` first takes a size sibling whose name, with the
size replaced, is exactly the card's name; the names left are translated in ONE AI Studio request, checked (article kept, no letters of the
other language) and written with shop meta templates and a keyword from the name. Only a failed translation leaves a defect that stops
the plan. Wrong product URLs: `scripts/hoegert/url_fix.php fix --config=<cfg> --ids=<pids> [--force=<pids>] --journal=<f> --redirects=<f>`
(only keywords without the card's article, -N suffixes whose base is free, --force cards); its RedirectMatch 301 lines go into
html/.htaccess (byte-wise, mixed line endings) of both sites. Attribute name fixes by exact old text:
`scripts/hoegert/attr_name_fix.php fix --config=<cfg> --tsv=scripts/hoegert/attr_name_fix.tsv --journal=<file>`.
Shared EANs (2026-12-22): the feed gives one EAN to two or three articles (14 EANs). The CT 124 parser (`/opt/projects/parser/hoegert.py`) writes
the first in-stock article under `<EAN>`, the next under `<EAN>-1` (moves when one sells out) and, since 2026-12-22, every offer also under
`<EAN>-<article>`. Cards of a shared EAN carry upc `BOC-<EAN>-<article>` (`scripts/hoegert/upc_rehook.php --feed=<feed>` + `upc_rehook.tsv`, the feed must give
that EAN to the article and to another one); `hoegert_import_new.php` keys and imports such offers the same way and warns about a card left
on the bare EAN; `hoegert_fix_existing.php` keeps such upc and moves a card on a bare shared EAN to it (kind `shared`). `match.py` takes the eopt
page of a shared EAN by the article; `photos.py` drops pictures of the other articles of the EAN (their pages and feed pictures) from the old
gallery and replaces such a main. A set (N1_) without its own eopt page takes the page of a size sibling set (`eopt_size`, build.py replaces
the size; every kit part must be one of our cards). build.py keeps the S<n> numbers of the last build/cards.json; a new series gets a number above every number in
build/texts/*.tsv; a new card never joins a one-card series (its text names that card's numbers), it gets a series and a text of its
own; without build/cards.json and with answered texts build.py stops. A new card is also added to cats_ls.json (split_series compares
categories). attr_fix.tsv: "-" in both values drops the row. Test a pipeline change on a copy of W (links for big dirs, copies of
maker/match.json, eopt.json, build/): only the cards meant to change may differ in content.json.
