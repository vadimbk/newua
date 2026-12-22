# gtin_mpn: maker article (mpn) and EAN (gtin) for the product markup

Fills empty `oc_product.mpn` (maker's article) and `oc_product.isbn` (EAN, labelled "EAN / GTIN" in the admin).
The `ean` field is NOT used: it holds UKTZED customs codes and SalesDrive reads `uktzed` from it.

The product page markup (`html/system/oct_microdata.ocmod.xml`, controller part) prints:
- `gtin` = `isbn`, else the EAN of a HOEGERT upc `BOC-<EAN>`; only with a valid check digit.
  `BOC-<EAN>-<article>` (one EAN shared by several articles) gives no gtin.
- `mpn` = `mpn`.

## Sources (2026-12-22)

| upc prefix | mpn | EAN |
|---|---|---|
| INT-, B-, St-, TME-, other V- | code after the prefix | Bosch: 12/13-digit value already in `ean`; Intertool: none anywhere (feeds, site, B2B cabinet, price, price tags; checked 2026-12-22) |
| GI- | code after the prefix | "EAN (GTIN) <ean>" in Allegro image captions inside the GI Prom feed descriptions (`--gi-feed`): one EAN per offer, unique, caption naming no other feed article; 266 cards on 2026-12-22. Dealer feed, grandinstrument.ua and toptul.com carry no EAN |
| V- YATO, VOREL, FLO, STHOR, LUND, FALA | key of `save/yato_20261221/toya.json` / `save/vorel_20261221/toya.json`, exact match (YT-8120 and YT-08120 are different products) | "Kod producenta" of the same record |
| BOC- (HOEGERT) | `<code>` of the eopt feed offer with the same EAN, else `(HT...)` in the name | from upc at render time, not stored |
| LP-, DVS-LP- (Lechpol: Rebel, Cabletech, VIPOW, Kemot, Intex, Dibeisi, Peiying, Quer, UNI-T, Krüger&Matz...) | none | `lechpol_ean.tsv` (`--lechpol`): lechpol.pl EANs checked by hand against our cards, verdict ok only. 2026-12-22: 77 + 679 cards; 80 codes rejected (other brand or size in our card, one code on several cards). Refresh: `lechpol_fetch.py` (parallel over RPROXY*, 6 s per thread) -> `lechpol_review.py` (flags brand / numbers / shared) -> read the flagged rows -> add rows to the tsv |
| UNI-T, Pro'sKit, Cynel, Virok, Tcom/EMT, Zhongdi | none | none on the maker pages; Zhongdi pages of German resellers carry the resellers' own EANs (426...), not used |
| FNIRSI (MAST, RCS, ALLS) | none | none: fnirsi.com (Shopify) hides variant barcodes in products.json and .js; fnirsi.cn pages and manuals show none (checked 2026-12-22) |
| EMT, DLS, MC, MAST, RCS, BIA, ALLS, DVS, PW | none: supplier-internal numbers | none |

An mpn is written only when the article appears in the RU or UK name (skipped ones go to skipped.tsv).
An EAN shared by two or more products is written to none of them.

## Run (after every import of new products; imports insert mpn='' and isbn='')

```bash
D=save/gtin_mpn_$(date +%Y%m%d)/ls; mkdir -p $D
lsphp74 scripts/gtin_mpn/export.php --db=ls > $D/export.jsonl
python3 -I scripts/gtin_mpn/build.py $D/export.jsonl $D \
  --toya save/yato_20261221/toya.json save/vorel_20261221/toya.json \
  --eopt save/hoegert_feedcheck_20261222/eopt_feed.xml \
  --gi-feed save/gi_struct_20261221/gi/src/toptul_feed.xml \
  --lechpol scripts/gtin_mpn/lechpol_ean.tsv
lsphp74 scripts/gtin_mpn/apply.php --db=ls --dir=$D            # dry run
lsphp74 scripts/gtin_mpn/apply.php --db=ls --dir=$D --apply    # writes, journal in $D
```

Use `--db=prod` with a prod export for prod. Then purge LSCache of the product pages (tag `page_product_product` / `P_<id>`).

## Google feed (ocext_feed_generator_google, 2026-12-22)

- Templates 2 (`ocext_google_feed-rus`, token 51295) and 3 (`product_rec`, token 26578) in
  `oc_ocext_feed_generator_google_setting`: gtin from the `isbn` column, mpn from the `mpn` column
  (`scripts/gtin_mpn/feed_settings.php --db=ls|prod --ids=2,3 --apply`). Template 1 maps mpn to our internal sku: not used, do not use it.
- Controller `catalog/controller/extension/feed/ocext_feed_generator_google.php` (base file, no OCMOD copy):
  gtin only with a valid check digit, else the HOEGERT EAN from upc; no `g:brand` for the manufacturers
  "Kitay" (China) and "Bez brenda" (No brand), written in Cyrillic in the DB; `g:identifier_exists` = no when there is no gtin and no brand + mpn pair.
- ls cannot build the full feed over HTTP (the LiteSpeed PHP process of ls runs out of memory at ~256 MB);
  run it from CLI with memory_limit=2G for checks.
