# SEO part 9 and catalog cleanup (2026-12-16)

Scripts used for the SEO part 9 rollout (5 category texts, blog article "soldering vs welding"),
the prod -> staging catalog sync and the cleanup that came with it. Applied on staging (`ls`)
and prod (`radioshop`) on 2026-12-16. All PHP scripts run with `lsphp74`; Python with `python3 -I`.
Every writing script is a dry run unless `--apply` is given and writes in one transaction.

Content data (texts, meta tags, alt texts, AI prompts) is Russian/Ukrainian and is not stored here;
it lives in the DB. Work directory layout the scripts expect: `ru/`, `uk_final/` (Markdown texts),
`gen/final/` (images), `out/`, `build/`, `part9_data.json`.

## DB helpers
| Script | Purpose |
| :- | :- |
| `q.php`, `qp.php`, `d.php` | Read-only SELECT on ls / prod (session forced READ ONLY) / decoded description |
| `dbtool.php` | mariadb-dump / load with credentials in a temp 0600 file (backups, prod -> ls sync) |
| `cmp.php` | Field-level diff of category and blog texts between ls and prod |

## Catalog cleanup
| Script | Purpose |
| :- | :- |
| `orphan_cleanup.php <config> [--apply]` | Delete rows that reference products missing in oc_product (17 tables, seo_url, url_alias) |
| `linkscan.php`, `linkocc.php` | Find internal links in texts that resolve to nothing; list every occurrence |
| `linkmap.php` | Propose replacements by model token (final map was reviewed by hand) |
| `linkfix.php <config> <map.tsv> [--apply]` | Replace or unlink broken links; keeps the plain/escaped storage form of each row |
| `resolve_imgs.py` | Find missing image files by path fix, same file name elsewhere, or cache thumbnail |
| `prod_gallery_fix.php <config> [--apply]` | Gallery fixes: own photos for RTF-5010/5020, drop duplicate ST-5601 row |
| `rename_img.php` | Give product 7816073 image a readable file name (ls run; prod done inline the same way) |
| `product_rename.php <config> <values.json> [--apply]` | Rename one product per language (GoldStar GS8855HD) |
| `blogimg.php` | ls only: rewrite absolute prod image URLs in blog texts to /image/ |
| `descimg.php` | List images referenced inside category/blog texts |

## SEO part 9
| Script | Purpose |
| :- | :- |
| `build_part9.py` | Markdown -> HTML (tables with inline styles, images, relative links) -> build/part9_build.json |
| `uklinks.py` | Rewrite RU links in UK texts to UK keywords |
| `deploy_part9.php <config> <build.json> <work_dir> [--apply]` | Category texts + meta (default_meta=1), uk rename/keyword of 104, new article, uk keyword of 182, images, .htaccess 301 |
| `update_part9_html.php <config> <build.json> [--apply]` | Re-write only description HTML (used for the table restyle) |

## AI helpers (browser panel on the VM, see tools/browser_panel.py)
| Script | Purpose |
| :- | :- |
| `llmcheck.py` | Send texts to AI Studio, ChatGPT and Grok for an LLM-trace and fact check |
| `translate.py` | RU -> UK translation in AI Studio; reads the answer from the code block |
| `uk_check.py` | Ukrainian 2019 orthography / russism pass in AI Studio |
| `ask_aistudio.py` | One prompt to AI Studio |
| `grok_images.py` | Generate images with Grok and download them through the page |
| `preview_table.py` | Render HTML with the theme CSS in the VM browser and screenshot it |

## Notes
- MariaDB NOW() is UTC, PHP date() is EET: write dates with SQL `now()` (a PHP date hid the new article for 2 hours on ls).
- Curl staging with `-H "Host: ls.radio-shop.com.ua"`; a Host with :4443 poisons the Redis menu cache.
- Backups: ls `save/ls_*_20261216*.sql.gz`, prod `save/prod_before_seo9_20261216.sql.gz`, `html/.htaccess.bak-20261216-*`.
