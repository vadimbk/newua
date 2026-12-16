#!/usr/bin/env python3
"""Build HTML for SEO part 9 from Markdown (ru/, uk_final/) and part9_data.json -> build/part9_build.json."""
import json, re, html

D = json.load(open("part9_data.json", encoding="utf-8"))

def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    def link(m):
        url = re.sub(r"^https?://(www\.)?radio-shop\.com\.ua", "", m.group(2))
        return '<a href="%s">%s</a>' % (url, m.group(1))
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)

def img_tag(path, alt):
    return ('<p><img src="/image/%s" alt="%s" width="1168" height="784" loading="lazy" '
            'style="max-width:100%%;height:auto;"></p>' % (path, html.escape(alt, quote=True)))

def md_to_html(md, images_after_h2=None, image_after_intro=None):
    """images_after_h2: {h2_index: tag} placed after the first paragraph of that section.
    image_after_intro: tag placed after the first paragraph of the text."""
    lines = md.strip("\n").split("\n")
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    out, i, h2n, para_done_in = [], 0, 0, set()
    pending = None
    intro_done = False
    def flush_para(buf):
        nonlocal pending, intro_done
        if not buf:
            return
        text = "<br>".join(inline(x) for x in buf)
        out.append("<p>%s</p>" % text)
        if image_after_intro and not intro_done and h2n == 0:
            out.append(image_after_intro); intro_done = True
        if pending is not None:
            out.append(pending); pending = None
    buf = []
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            flush_para(buf); buf = []; i += 1; continue
        if ln.startswith("## "):
            flush_para(buf); buf = []
            h2n += 1
            out.append("<h2>%s</h2>" % inline(ln[3:].strip()))
            pending = (images_after_h2 or {}).get(h2n)
            i += 1; continue
        if ln.startswith("|"):
            flush_para(buf); buf = []
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r if c)]
            W = ('<div style="overflow-x:auto;-webkit-overflow-scrolling:touch;margin:18px 0 26px;'
                 'border:1px solid #dfe6d6;border-radius:10px;">')
            T = 'style="width:100%;min-width:560px;border-collapse:collapse;font-size:14px;line-height:1.5;color:#212529;margin:0;"'
            TH = ('style="background:#eef7e1;color:#2a3a14;font-weight:600;text-align:left;vertical-align:bottom;'
                  'padding:12px 14px;border-bottom:2px solid #71be00;"')
            RH = 'style="font-weight:600;text-align:left;vertical-align:top;padding:11px 14px;border-top:1px solid #e8ede4;color:#2a3a14;"'
            TD = 'style="vertical-align:top;padding:11px 14px;border-top:1px solid #e8ede4;"'
            t = [W, '<table %s>' % T]
            t.append("<thead><tr>%s</tr></thead><tbody>" % "".join('<th scope="col" %s>%s</th>' % (TH, inline(c)) for c in rows[0]))
            for n, r in enumerate(rows[1:]):
                bg = ' style="background:#fafcf7;"' if n % 2 else ''
                cells = ['<th scope="row" %s>%s</th>' % (RH, inline(r[0]))] + ['<td %s>%s</td>' % (TD, inline(c)) for c in r[1:]]
                t.append("<tr%s>%s</tr>" % (bg, "".join(cells)))
            t.append("</tbody></table></div>")
            out.append("".join(t))
            if pending is not None:
                out.append(pending); pending = None
            continue
        m_ol = re.match(r"^\d+\.\s+(.*)", ln); m_ul = re.match(r"^-\s+(.*)", ln)
        if m_ol or m_ul:
            flush_para(buf); buf = []
            tag = "ol" if m_ol else "ul"; rx = r"^\d+\.\s+(.*)" if m_ol else r"^-\s+(.*)"
            items = []
            while i < len(lines) and re.match(rx, lines[i]):
                items.append(re.match(rx, lines[i]).group(1)); i += 1
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % inline(x) for x in items), tag))
            if pending is not None:
                out.append(pending); pending = None
            continue
        buf.append(ln.strip()); i += 1
    flush_para(buf)
    return "\n".join(out)

def first_para_text(md):
    for block in md.split("\n\n"):
        b = block.strip()
        if b and not b.startswith("#"):
            return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", b).replace("**", "")
    return ""

res = {"categories": [], "article": None, "images": [], "blog_uk_keyword": D["blog_uk_keyword"], "htaccess_redirect": D["htaccess_redirect"]}
for c in D["categories"]:
    path = D["image_dir_category"] + c["image"]
    res["images"].append(["gen/final/" + c["image"], path])
    entry = {"category_id": c["category_id"], "lang": {}, "rename": c.get("rename", {}), "uk_keyword": c.get("uk_keyword")}
    for lang, folder in (("2", "ru/"), ("3", "uk_final/")):
        md = open(folder + c["md"], encoding="utf-8").read()
        entry["lang"][lang] = {"html": md_to_html(md, image_after_intro=img_tag(path, c["alt"][lang])),
                               "meta_title": c["meta"][lang]["title"], "meta_description": c["meta"][lang]["description"]}
    res["categories"].append(entry)
A = D["article"]
art = {"blogcategory_id": A["blogcategory_id"], "cover": D["image_dir_blog"] + A["cover"], "lang": {}, "keyword": A["keyword"]}
res["images"].append(["gen/final/" + A["cover"], art["cover"]])
for im in A["inline"]:
    res["images"].append(["gen/final/" + im["image"], D["image_dir_blog"] + im["image"]])
for lang, folder in (("2", "ru/"), ("3", "uk_final/")):
    md = open(folder + A["md"], encoding="utf-8").read()
    imgs = {im["after_h2"]: img_tag(D["image_dir_blog"] + im["image"], im["alt"][lang]) for im in A["inline"]}
    art["lang"][lang] = {"name": A["name"][lang], "html": md_to_html(md, images_after_h2=imgs),
                         "shot": first_para_text(md), "meta_title": A["meta"][lang]["title"], "meta_description": A["meta"][lang]["description"]}
res["article"] = art
json.dump(res, open("build/part9_build.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for c in res["categories"]:
    for l, v in c["lang"].items():
        print(c["category_id"], l, "chars", len(v["html"]), "img", v["html"].count("<img"), "links", v["html"].count("<a href"), "tables", v["html"].count("<table"), "h2", v["html"].count("<h2>"))
for l, v in art["lang"].items():
    print("article", l, "chars", len(v["html"]), "img", v["html"].count("<img"), "links", v["html"].count("<a href"), "tables", v["html"].count("<table"), "h2", v["html"].count("<h2>"), "shot", len(v["shot"]))
