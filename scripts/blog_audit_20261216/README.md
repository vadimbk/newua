# Blog audit (2026-12-16)

Wave 0 of the blog audit: technical fixes for all active blog articles, no wording changes. Applied on staging (`ls`) only.
All PHP scripts run with `lsphp74`; every writing script is a dry run unless `--apply` is given and writes in one transaction.

`lib.php` is shared by the rewrite scripts. The storefront renders `html_entity_decode(description, ENT_QUOTES)` and the
stored rows mix several escaping styles (`&ndash;` single-escaped, `&#39;`, `&amp;amp;` in hrefs), so a byte-exact
re-encode is impossible for many rows. Every transform therefore works on the rendered HTML and a changed row is stored
as `htmlspecialchars(ENT_QUOTES)`, which decodes back to exactly the new HTML (checked per row).

| Script | Purpose |
| :- | :- |
| `seo_keywords.php <config> <out.tsv> [--skip=ID/LANG,..] [--set=ID/LANG:kw,..] [--apply]` | Add missing blog SEO keywords (UK transliterated from the UK name) |
| `imgfix.php <config> <map.tsv> [--apply]` | Replace or remove images by src (Google-hosted images localised to `image/catalog/blog/legacy/`) |
| `normalize.php <config> [--ids=..] [--show=ID/LANG] [--apply]` | Markup to the style of article 346: relative links, image attributes, 346 table styles, cleanup, plain quotes and dashes; verifies visible text per row |
| `links.php <config> [--apply]` | Links in the row's own language, drop junk `?search=` on product links, unwrap links to disabled products and placeholders |
| `linkmap.php <config> <map.tsv> [--apply]` | Replace exact hrefs by a map (final targets of redirect chains) |
| `meta_fix.php <config> meta_sheet_1111.tsv [--apply]` | SEO sheet "11.11" (errors fixed in the TSV) for categories and ocfilter landing pages, 4 new landing pages, 6 category names; one correct description tail for every page with the agency "30 000" template, default_meta=1 |
| `resolve_pages.php <config> <tsv>` | Map storefront paths to category_id / ocfilter_page_id |
| `lscache_purge_meta.php [--apply]` | Delete staging LSCache entries of pages that carry the meta template (matched by URL key in the entry header) |
| `snap.php <config>` | Snapshot of visible text per row, used to prove that a rewrite did not change wording |
| `preview_article.py <html> <out.png> <width>` | Render a description with the theme CSS in the VM browser (images inlined; the VM cannot reach staging) |
| `shot_page.py` | Screenshot a live page in the VM browser (works for prod, not for staging) |

The `.htaccess` block "Redirect blog article technical URLs to SEO URLs" (110 rules) sends the old
`index.php?route=octemplates/blog/oct_blogarticle&blogarticle_id=N` URLs to the new keywords.

Meta notes: `meta_sheet_1111.tsv` holds the sheet with these fixes: UK "складані" (not "складні"), "Знімач", Latin "Proskit",
"SIM-карт", UK tool name "обтискач", missing "купить" added, capitalisation. Not applied: 5 rows without a page or filter value,
8 rows with two filter parameters (the module cannot serve them, see page 398), the disabled page 398.

Backups: `save/ls_meta_before_1111_20261216.sql.gz` (category and ocfilter page descriptions), `save/ls_blog_before_audit_20261216.sql.gz` (before everything), `save/ls_blog_before_normalize_20261216.sql.gz`
(after keywords and image fix), `html/.htaccess.bak-20261216-blogaudit`.
