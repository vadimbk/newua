# BAKU cards (manufacturer 44): enrichment, ls+prod+SalesDrive 2026-12-23

209 cards (7817273 is a disabled WEP station under BAKU, not touched). Work data: `save/baku_20261223`. PHP = lsphp74.

1. `dump.php`, `attrs_dump.php <config>` -> `dump_ls_0.json`, `attrs_ls_0.json`.
2. `fetch.py`, `parse.py` (bakutool.com product pages, Masterclub), `match.py` -> hand-checked `match.tsv`; dealer facts in `<work>/dealers`.
3. `photos_get.py`, `sheet.py` (contact sheets), choice by eye in `photos_pick.tsv`, `photo_conv.py` -> `image/catalog/product/baku/m`.
4. `jobs.py`, `split.py <work> <n>`; content agents by `agent_task.md` + `rules.md`, one pass.
5. `content.py <work>`: answers + `<work>/fixes.json` (hand fixes) + `names.tsv` (one parameter = one name) -> checks, `content.json`, `check.tsv`.
6. `baku_enrich.php plan|apply|rollback`; stops when a card changed since the plan. ls journal: `before_ls_20261223_160657.json`.
7. `mpn.py` -> `gtin/plan.tsv`, `gtin_mpn/apply.php --db=ls --dir=<work>/gtin --apply`. No mpn when one model stands on several cards. No EAN in any source.
8. `slugs.php`, `purge.py cache pids.json slugs.txt delete k/2`, `live_check.py <work> 209 ls k/2` (two parts at once).

Source traps: maker tables are copied between models (BK-2000 60 W, BA-222); bakutool.com sitemap is hacked, use only the product pages/API.
Meter limits come from the panel photo (A830L 600 V/10 A, BA-890D, BA-28, BA-18B 10 A, BK-890B 750 V AC), not from the old card.

Prod: the same `content.json` with `--config=<prod config> --save=<work>/prod`, journal `prod/before_radioshop_20261223_163103.json`; cache purge in 6 parts, two at a time; SalesDrive by `salesdrive_push.php --no-price`.

Cleaned 2026-12-25: `save/baku_20261223` keeps the rollback journals, `content.json`, `fixes.json`, `check.tsv`, photo lists, dealer facts and mpn plans.
Downloaded pages, raw photos, contact sheets and dumps are deleted, so steps 1-5 and `sheet.py` need a new download. New facts now come from the
supercatalog: `scripts/SUPERCATALOG_PLAYBOOK.md`.
