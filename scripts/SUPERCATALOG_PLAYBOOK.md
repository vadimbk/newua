# Playbook: update of the shop range from the supercatalog API

Source: product catalogue on CT 108, `http://10.100.0.108:8080/v1/`. It gives facts of the makers (names, texts, parameters, photos, PDF,
related products). It has **no prices, no stock** and it only reads. Every call below was run on 2026-12-25 against the prod cards.
API description: CT 108 `/opt/tools/docs/api.md`; a new or poor brand is fixed there (`docs/brand-parser-playbook.md`), not in the shop.

## 1. Rules

- Key: `TOOLBASE_API_KEY` in `/var/www/ls.radio-shop.com.ua/.env` (TOOLBASE without S). Never print it, never put it into a page or into git.
- Facts of a brand come from the API. Do not open the maker's site: a gap in the catalogue is reported as work for its parser.
- `CATALOG_DB_*` in the same `.env` is a read-only account (`SELECT`). It is not needed for this playbook, everything comes from the API.
- Order: plan -> owner's yes -> ls -> live check -> owner's yes -> prod -> SalesDrive. Models (AI Studio, agents, Spark) run only inside an approved plan.
- Never touched: price, stock, status, categories, URLs. Names and meta only by a separate order.
- An API error or a product in `missing` never deletes or empties anything in the shop.
- Work data: `save/supercatalog_<brand>_<yyyymmdd>/`. Links that must survive: `scripts/supercatalog/links_<brand>.tsv` (git).

## 2. What to run when

| Task | Steps |
|---|---|
| Brand for the first time | 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 |
| Refresh of a linked brand | `changes` (step 4) -> only the changed cards through 5-9; `new` (section 10) -> `match` again |
| New goods of a supplier | section 10, then 5-9 for the new ids |
| Card not found in the catalogue | list with stock for the parser of the brand, the card stays as it is |

## 3. Match the cards

Tools, all in git: `scripts/supercatalog/shop.php` (cards of a brand, read only) and `sc.py` (API client: `match`, `pull`, `changes`, `new`, `glossary`).

```bash
cd /var/www/ls.radio-shop.com.ua; B=baku; NAME=BAKU; MID=44      # catalogue code, brand name and manufacturer_id of the shop
S=scripts/supercatalog; W=save/supercatalog_${B}_$(date +%Y%m%d); PHP=/usr/local/lsws/lsphp74/bin/php
LS=html/config.php; R=/var/www/radio-shop.com.ua; PR=$R/html/config.php; mkdir -p $W/ls $W/prod
$PHP $S/shop.php $PR $NAME > $W/shop.json    # prod: the real stock
python3 $S/sc.py match $W $B
```

These variables are used in every command below.

Reading the result:
- `links.tsv`: product_id, catalogue id, version, article, name. Look through the names once.
- `review.tsv`: quantity is the second column, begin with the goods in stock.
- **Never swap BA and BK, never match by a code cut out of a name**: BA-603D+ and BK-603D are different stations, and "heater for BK-878L"
  matched the station itself. A pair found by reading is added to `links.tsv` by hand.
- One product on several cards = a family page (screwdriver tips, wick widths). Only what is common to the family may be used, never sizes.
- A card without `mpn` gets it first (`scripts/gtin_mpn`), then it is matched again; spare parts and tips without a model are paired by hand or stay out. Never an mpn from a supplier code (MC, EMT, MAST ...).

## 4. Take the cards, later only the changes

`python3 $S/sc.py pull $W` writes `cards.json` and fills the versions. Then copy `links.tsv` to `scripts/supercatalog/links_<brand>.tsv`.

Refresh: put that file into a new work folder as `links.tsv`, run `changes`. It changes nothing in the shop. Pull only the pairs of
`changed.txt` and compare with the previous `cards.json`: only the fields that differ go on. The version does not depend on `langs`.

Files: `GET http://10.100.0.108:8080` + `url` of the card, same key. Send `If-None-Match: "<etag>"`, 304 = the same file. Compare tags, not the
number in the address. Originals reach several MB, they are never put into the shop as they are (step 7).

## 5. Languages and translation

`lang.tsv` says for every card, field and language what to do:

| State | Action |
|---|---|
| `official` | the maker's own text: use it, no translation. Check that it really is in that language |
| `translated` | a translation stored in the catalogue: use it after reading |
| `from en` / `from de` | translate, uk and ru **both from this source**, never one from the other |
| `from uk` / `from ru` | the maker's text exists only in the other shop language: translate from it |
| `no source` | nothing to translate: the card keeps its text, nothing is invented |

BOSCH has official uk and ru for almost every linked card; BAKU is English only.

**First look at what the card already has.** A card with full uk and ru texts is not translated again: only facts it lacks are taken. Of the 98 linked
BAKU cards none needed a translated text on 2026-12-25.

Translate as little as possible, in this order:
1. **Parameter names**: the RU/UK attribute pair the shop already uses (`attrs_dump.php`), then the glossary, only then a translation.
2. **Parameter values**: numbers, units and codes are not translated, only units are put into the shop form. Whole values: glossary first.
3. **What is left**, each distinct phrase once, goes to AI Studio (skill `aistudio-translate`, `tools/aistudio_translate.py`) in one run:
   self-contained prompt, the glossary `term` rows that occur in the texts, lines `id<TAB>text`, answer `id<TAB>uk<TAB>ru`.
   AI Studio busy: do not wait, take the fallback named in the approved plan.

Glossary (common for all brands; kinds: `name`, `value` = the whole string, `term` = a word inside a text): `python3 $S/sc.py glossary $W`.
Compare names without letter case. On 2026-12-25 it has 95 terms and covers 22 of the 244 parameter names of the linked BAKU cards (125 of 575 rows).

Check the answer by script and by reading, one pass, fixes by hand:
- every id is back, nothing is empty; the numbers and model codes of the source, uk and ru are the same;
- no Russian letters in uk, no Ukrainian letters in ru, no Chinese left; no `<`, `>`, `&` in plain strings, straight quotes only;
- uk wording by the shop rules (`scripts/baku_enrich/rules.md`, section Text);
- a term that was checked and is missing in the glossary is proposed to the owner; it is added on CT 108 with `lib/glossary.py load`, not from the shop.

## 6. Build the content

- Trust: the card's own checked facts, then the catalogue. A difference (power, limits, size) goes to a list and is settled before the write.
  BAKU copies tables between models; `status: unknown` means an old product known from archives or dealers, read it with more care.
- Every fact and attribute the card has now stays. Count attributes per card before and after: none may lose any without a reason in the list.
- Parameters -> attributes, one row each. Kit -> list in the description, purpose -> paragraph, functions -> list; rare parameters -> attribute group 33.
- `weight`, `length` ... are grams and millimetres of the product; `weight_gross`, `pack_*` are the package. Never mix them. They become attributes;
  the `weight` and size columns of `oc_product` are not filled without the owner's decision (delivery cost).
- Not used: MOQ, OEM/ODM, certificates, warranty, 110 V variants, shop names.
- `description` is markdown from outside: convert paragraphs and lists to clean `<p>`, `<ul>`, no other HTML.
- `article` -> `oc_product.mpn`, `ean` -> `oc_product.isbn`, only into empty fields. **Never `oc_product.ean`: it holds UKTZED.**
- `related` / `belongs_to` and PDF: no agreed place in the card yet, list them, do not write.

## 7. Photos

Only cards where the catalogue has more or better pictures. Read the model on the picture (contact sheet, `baku_enrich/sheet.py`), drop another
model, logos, text in Chinese and near-duplicates. Then as in `baku_enrich/photo_conv.py`: white background, at most 1200 px, jpg q90,
`nice`, 2 processes. The old main photo moves to the gallery, it is not lost.

## 8. Write to ls

First time for a brand: copy `scripts/baku_enrich/{dump,attrs_dump,slugs,baku_enrich}.php` and `purge.py` to `scripts/<brand>_enrich`, change
`manufacturer_id=44` / `M_44` and the photo folder. `E` is that folder.

```bash
E=scripts/baku_enrich
$PHP $E/dump.php $LS > $W/ls/dump.json;   $PHP $E/attrs_dump.php $LS > $W/ls/attrs.json
$PHP $E/dump.php $PR > $W/prod/dump.json; $PHP $E/attrs_dump.php $PR > $W/prod/attrs.json
python3 $S/baku_facts.py $W $W/ls/dump.json $W/ls/attrs.json $W/ls      # content.json + photos; copy the script for another brand
$PHP $E/baku_enrich.php plan --config=$LS --save=$W/ls                  # "attrs change" and "del" must be 0 when only adding
```

Show the owner: number of cards, texts, attributes, photos, new attribute names, values that disagree. **Wait for the yes.** Then:

```bash
$PHP $E/baku_enrich.php apply --config=$LS --save=$W/ls                 # one transaction, journal before_*.json, reads everything back
$PHP $E/slugs.php $LS > $W/ls/slugs.tsv
python3 -c "import json,sys; w=sys.argv[1]; c=json.load(open(w+'/content.json')); json.dump(list(c),open(w+'/pids.json','w')); open(w+'/ids.txt','w').write(','.join(c)); open(w+'/slugs.txt','w').write('\n'.join(k for p,l,k in (x.rstrip('\n').split('\t') for x in open(w+'/slugs.tsv')) if p in c))" $W/ls
for k in 0 1; do nice -n 19 python3 $E/purge.py cache $W/ls/pids.json $W/ls/slugs.txt delete $k/2 & done; wait
python3 $S/live_check.py $W/ls ls                                       # every card, RU and UK, expected "0 with remarks"
```

New mpn / EAN go separately by `scripts/gtin_mpn/apply.php`.

## 9. Prod and SalesDrive

Each of the two needs the owner's yes. Before **every** prod write look at the clock: no writes from :15 to :30 at 08, 12, 16 and 20 h (supplier crons).

```bash
python3 $S/baku_facts.py $W $W/prod/dump.json $W/prod/attrs.json $W/prod     # from the prod dump: prod may hold other markup
cp -n html/image/catalog/product/baku/m/*_sc*.jpg $R/html/image/catalog/product/baku/m/
$PHP $E/baku_enrich.php plan --config=$PR --save=$W/prod; date
$PHP $E/baku_enrich.php apply --config=$PR --save=$W/prod
$PHP $E/slugs.php $PR > $W/prod/slugs.tsv      # then the python3 -c line of step 8 with $W/prod
for r in 0 2 4; do for k in $r $((r+1)); do nice -n 19 python3 $E/purge.py $R/cache $W/prod/pids.json $W/prod/slugs.txt delete $k/6 & done; wait; done
python3 $S/live_check.py $W/prod prod
$PHP scripts/salesdrive_push.php --root=$R --ids=$(cat $W/prod/ids.txt) --no-price          # dry run; the same with --send after the yes
```

Attributes go by the RU+UK name pair, never by id. Disabled cards are skipped by SalesDrive.

Undo: `$PHP $E/baku_enrich.php rollback --config=... --journal=<before_*.json>`, then purge again.

Finish: copy `links.tsv` to `$S/links_$B.tsv`, commit only the own files, clean the work folder. Keep `links.tsv`, `review.tsv`, `cards.json` (base for the
next `changes`), `content.json`, the journals; delete raw photos, dumps, plans, slugs.

## 10. New goods

The API knows no price or stock, so a card is created **only for goods of a supplier's feed**, never from the catalogue alone.
`python3 $S/sc.py new $W $B <after id>` shows what the catalogue has got since the last time. Use it to match again the cards of `review.tsv` and to
ask the suppliers for goods the shop does not sell; keep the printed id in the first line of the work notes. BAKU: 430 products, BOSCH: 33609.

1. Feed rows in stock that the shop does not have (by upc = prefix + supplier code; also by mpn and EAN, so that no second card appears).
2. `POST match` by EAN and article. A sure pair gives the content, no pair = the supplier's content, the row goes to the list for the parser.
3. The card is created by the importer of that supplier (`GI_`, `HOEGERT_`, `INTERTOOL_PLAYBOOK.md`): price, stock, category, upc, URL come from there.
4. In the same run: both languages, mpn and EAN, then `supplier_ads/clean.php` and `supplier_ads/textfix.php`.
5. Then steps 5-9 for the new ids.

## 11. Limits and state on 2026-12-25

- 500 items in `match` and `versions`, 100 ids in `products`, 500 products per page of a brand list; more = 400. 401 = key, 429 / 5xx = stop and repeat later.
- Brands in the catalogue: `bosch`, `baku` (`GET /v1/brands`). A brand that is not there cannot be matched by article.
- Match by the strict rules of step 3 (prod cards): see the table.

| Brand | Cards | Sure | Review | Languages of the sure ones |
|---|---|---|---|---|
| BOSCH | 563 | 559 | 4 | params uk+ru official 558; description official uk 520, ru 532; to translate uk 34, ru 22; no source 5 |
| BAKU | 209 | 98 | 111 (83 in stock): 65 without mpn, 46 not in the catalogue | English only (72 descriptions, 87 parameter sets); the cards have their own uk+ru texts |

BAKU, 2026-12-25, ls + prod: the 98 sure cards already had full RU+UK texts, so nothing was translated. Only facts and photos the cards did not have:
32 cards, 63 attribute rows, 5 texts (RU+UK), 14 photos; the other 66 stay. SalesDrive: 32 sent without prices.

- `baku_facts.py` only adds: it stops when the card already has the attribute.
- Build `content.json` for ls and for prod separately, each from its own fresh dump: a card saved in the prod admin has other markup.
- The admin editor stores the apostrophe as `&#39;`; put a plain apostrophe before the write, else the read-back of `apply` stops and rolls back.
- A value that disagrees with the card is listed for the owner, the card keeps its own.
- Undo: `baku_enrich.php rollback --config=<config> --journal=save/supercatalog_baku_20261225/<ls|prod>/before_*.json`.
