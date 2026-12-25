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

Read-only client. Save the two blocks to the work folder as `shop.php` and `sc.py`.

```php
<?php
// shop.php <config.php> <brand>: read only, cards of a brand as JSON
require $argv[1];
$m = new mysqli(DB_HOSTNAME, DB_USERNAME, DB_PASSWORD, DB_DATABASE, (int)DB_PORT); $m->set_charset('utf8mb4');
$b = $m->real_escape_string($argv[2]);
$r = $m->query("SELECT p.product_id, b.name brand, p.mpn, p.isbn, p.upc, p.status, p.quantity, d.name FROM oc_product p JOIN oc_manufacturer b ON b.manufacturer_id=p.manufacturer_id JOIN oc_product_description d ON d.product_id=p.product_id AND d.language_id=3 WHERE b.name='$b' ORDER BY p.product_id");
if (!$r) { fwrite(fopen('php://stderr', 'w'), $m->error . "\n"); exit(1); }
echo json_encode($r->fetch_all(MYSQLI_ASSOC), JSON_UNESCAPED_UNICODE);
```

```python
#!/usr/bin/env python3
"""sc.py match <dir> <brand code>   shop.json -> links.tsv (sure pairs) + review.tsv (a person decides)
sc.py pull <dir>                 links.tsv -> cards.json (uk, ru, en, de) + lang.tsv (what has to be translated)
sc.py changes <dir>              links.tsv against the live versions -> changed.txt
sc.py new <dir> <brand code> [after id]   products of the brand added after that id -> new.tsv, prints the id for the next time
sc.py glossary <dir>             checked terms -> glossary.tsv (term, kind, uk, ru)"""
import collections, json, sys, urllib.request
ENV = '/var/www/ls.radio-shop.com.ua/.env'; API = 'http://10.100.0.108:8080/v1/'
KEY = next(l.split('=', 1)[1].strip().strip('"\'') for l in open(ENV) if l.startswith('TOOLBASE_API_KEY='))
def call(path, data=None):
    q = urllib.request.Request(API + path, None if data is None else json.dumps(data).encode(), {'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(q, timeout=90))   # any error stops the run, nothing is guessed
def parts(x, n): return [x[i:i + n] for i in range(0, len(x), n)]
def links(d): return [l.rstrip('\n').split('\t') for l in open(d + '/links.tsv')]
cmd, d = sys.argv[1:3]
if cmd == 'match':
    shop = json.load(open(d + '/shop.json')); ask = []; sure = []; review = []
    for c in shop:
        i = {k: v for k, v in {'brand': sys.argv[3], 'ean': c['isbn'], 'article': c['mpn'], 'model': c['mpn']}.items() if v}
        if len(i) > 1: ask.append((c, i))
        else: review.append((c, 'no mpn and no EAN', []))
    res = [r for p in parts(ask, 500) for r in call('match', {'items': [i for _, i in p]})['results']]
    for (c, i), r in zip(ask, res):
        k = r['candidates']; by = k[0]['matched_by'] if k else []
        code = any(x.startswith(('article', 'model')) for x in by)
        if not k: review.append((c, 'not in the catalogue', k))
        elif len(k) > 1: review.append((c, 'several candidates', k))
        elif 'article' in i and not code: review.append((c, 'EAN fits, article differs', k))
        else: sure.append((c, k[0]))
    n = collections.Counter(k['id'] for _, k in sure)
    review += [(c, 'one product on several cards', [k]) for c, k in sure if n[k['id']] > 1]
    sure = [(c, k) for c, k in sure if n[k['id']] == 1]
    with open(d + '/links.tsv', 'w') as f:
        for c, k in sure: print(c['product_id'], k['id'], '', k['article'] or '', c['name'], sep='\t', file=f)
    with open(d + '/review.tsv', 'w') as f:
        for c, why, k in review: print(c['product_id'], c['quantity'], why, c['mpn'], c['name'], '; '.join('%s %s' % (x['id'], x['article']) for x in k), sep='\t', file=f)
    print('cards', len(shop), 'sure', len(sure), 'review', dict(collections.Counter(w for _, w, _ in review)))
elif cmd == 'pull':
    L = links(d); C = {}; gone = []
    for p in parts([int(x[1]) for x in L], 100):
        r = call('products', {'ids': p, 'langs': ['uk', 'ru', 'en', 'de']}); C.update((x['id'], x) for x in r['products']); gone += r['missing']
    json.dump(C, open(d + '/cards.json', 'w'), ensure_ascii=False, indent=1)
    with open(d + '/links.tsv', 'w') as f:
        for x in L: x[2] = C[int(x[1])]['version'] if int(x[1]) in C else x[2]; print(*x, sep='\t', file=f)
    n = collections.Counter()
    with open(d + '/lang.tsv', 'w') as f:
        for x in L:
            t = C.get(int(x[1]), {}).get('texts', {})
            for field in ('description', 'params'):
                src = next((l for l in ('en', 'de', 'uk', 'ru') if t.get(l, {}).get(field)), None)
                for l in ('uk', 'ru'):
                    s = 'official' if t.get(l, {}).get(field) and not t[l]['translated_from'] else 'translated' if t.get(l, {}).get(field) else 'from ' + src if src else 'no source'
                    n[field, l, s] += 1; print(x[0], x[1], field, l, s, sep='\t', file=f)
    print('cards', len(C), 'missing', gone); [print(*k, v) for k, v in sorted(n.items())]
elif cmd == 'changes':
    L = links(d); V = {}; gone = []
    for p in parts([int(x[1]) for x in L], 500): r = call('versions', {'ids': p}); V.update(r['versions']); gone += r['missing']
    ch = [x for x in L if x[1] in V and V[x[1]] != x[2]]
    open(d + '/changed.txt', 'w').write(''.join('%s\t%s\n' % (x[0], x[1]) for x in ch)); print('linked', len(L), 'changed', len(ch), 'missing', gone)
elif cmd == 'new':
    after = int(sys.argv[4]) if len(sys.argv) > 4 else 0; page = after; P = []
    while page is not None: r = call('brands/%s/products?after=%d' % (sys.argv[3], page)); P += r['products']; page = r['next']
    with open(d + '/new.tsv', 'w') as f:
        for p in P: print(p['id'], p['article'] or '', p['kind'] or '', p['created'], p['name'] or '', sep='\t', file=f)
    print('new', len(P), 'next time after', max([p['id'] for p in P] + [after]))
elif cmd == 'glossary':
    T = call('glossary')['terms']
    with open(d + '/glossary.tsv', 'w') as f:
        for x in T: print(x['term'], x['kind'], x['texts'].get('uk', ''), x['texts'].get('ru', ''), sep='\t', file=f)
    print('terms', len(T))
```

```bash
R=/var/www/ls.radio-shop.com.ua; W=$R/save/supercatalog_baku_$(date +%Y%m%d); PHP=/usr/local/lsws/lsphp74/bin/php
$PHP $W/shop.php /var/www/radio-shop.com.ua/html/config.php BAKU > $W/shop.json    # prod: the real stock
python3 $W/sc.py match $W baku
```

Reading the result:
- `links.tsv`: product_id, catalogue id, version, article, name. Look through the names once.
- `review.tsv`: quantity is the second column, begin with the goods in stock.
- **Never swap BA and BK, never match by a code cut out of a name**: BA-603D+ and BK-603D are different stations, and "heater for BK-878L"
  matched the station itself. A pair found by reading is added to `links.tsv` by hand.
- One product on several cards = a family page (screwdriver tips, wick widths). Only what is common to the family may be used, never sizes.
- A card without `mpn` gets it first (`scripts/gtin_mpn`), then it is matched again; spare parts and tips without a model are paired by hand or stay out. Never an mpn from a supplier code (MC, EMT, MAST ...).

## 4. Take the cards, later only the changes

`python3 $W/sc.py pull $W` writes `cards.json` and fills the versions. Then copy `links.tsv` to `scripts/supercatalog/links_<brand>.tsv`.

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

BOSCH has official uk and ru for almost every linked card; BAKU is English only, so every text and parameter needs translation.

Translate as little as possible, in this order:
1. **Parameter names**: the RU/UK attribute pair the shop already uses (`attrs_dump.php`), then the glossary, only then a translation.
2. **Parameter values**: numbers, units and codes are not translated, only units are put into the shop form. Whole values: glossary first.
3. **What is left**, each distinct phrase once, goes to AI Studio (skill `aistudio-translate`, `tools/aistudio_translate.py`) in one run:
   self-contained prompt, the glossary `term` rows that occur in the texts, lines `id<TAB>text`, answer `id<TAB>uk<TAB>ru`.
   AI Studio busy: do not wait, take the fallback named in the approved plan.

Glossary (common for all brands; kinds: `name`, `value` = the whole string, `term` = a word inside a text): `python3 $W/sc.py glossary $W`.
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

Copy the scripts of the last brand (`scripts/baku_enrich`) and change the brand first: `manufacturer_id=44` in dump/slugs, `M_44` in purge.py, photo folder.

1. `dump.php`, `attrs_dump.php` -> dump of ls and of prod **before the first write** (needed again in step 9).
2. `content.json` (pid -> desc, attrs, del, main, extra) with the checks of `content.py`; read a sample of whole cards yourself.
3. `baku_enrich.php plan` -> show the owner: number of cards, texts, attributes, photos, conflicts, some finished cards. **Wait for the yes.**
4. `apply` (one transaction, journal, stops if a card changed since the plan), then identifiers by `scripts/gtin_mpn/apply.php`.
5. Read back from the DB, `purge.py` (LSCache), `live_check.py`: RU and UK pages, always with `text/html` in Accept.

## 9. Prod and SalesDrive

1. Compare prod with the first prod dump; cards edited there meanwhile are merged by hand.
2. Copy the photos, then `plan` / `apply` with the prod config. Attributes go by the RU+UK name pair, never by id.
3. Before **every** prod write check the clock: no writes from :15 to :30 at 08, 12, 16 and 20 h (supplier crons).
4. Purge in parallel parts, live check on prod.
5. `scripts/salesdrive_push.php --root=/var/www/radio-shop.com.ua --ids=... --no-price`: dry run, then `--send`. Disabled cards are skipped.
6. Commit only the own files, save the new `links_<brand>.tsv`.

Undo: `baku_enrich.php rollback --config=... --journal=<before_*.json>`.

## 10. New goods

The API knows no price or stock, so a card is created **only for goods of a supplier's feed**, never from the catalogue alone.
`sc.py new $W <brand> <after id>` shows what the catalogue has got since the last time. Use it to match again the cards of `review.tsv` and to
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
| BAKU | 209 | 98 | 111 (83 in stock): 65 without mpn, 46 not in the catalogue | English only: 72 descriptions and 87 parameter sets to translate; 26 have no description |

BAKU, 2026-12-25, ls + prod: the 98 sure cards already had full RU+UK texts, so nothing was translated. Only facts and photos the cards did not have:
32 cards, 63 attribute rows, 5 texts (RU+UK), 14 photos; the other 66 stay. SalesDrive: not sent yet.

- Tools: `scripts/supercatalog/baku_facts.py` (additions only, stops when the card already has the attribute), then `baku_enrich.php plan|apply`, `purge.py`,
  `scripts/supercatalog/live_check.py <dir> ls|prod`. Links: `scripts/supercatalog/links_baku.tsv`.
- Build `content.json` for ls and for prod separately, each from its own fresh dump: a card saved in the prod admin has other markup.
- The admin editor stores the apostrophe as `&#39;`; put a plain apostrophe before the write, else the read-back of `apply` stops and rolls back.
- A value that disagrees with the card is listed for the owner, the card keeps its own.
- Undo: `baku_enrich.php rollback --config=<config> --journal=save/supercatalog_baku_20261225/<ls|prod>/before_*.json`.
