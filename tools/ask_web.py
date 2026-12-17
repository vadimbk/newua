#!/usr/bin/env python3
"""ask_web.py - answer a question from live web pages through Open WebUI on the DGX Spark.

Free: search (DuckDuckGo inside Open WebUI), page reading and the answer all run on the Spark,
not through paid model tokens. Every answer lists the sources it was built from.

Modes:
  default  Open WebUI chat with features.web_search (Open WebUI searches and injects results).
           If the model replies NOT_FOUND, the deep mode runs automatically (unless --no-deep).
  --deep   the script itself: search queries -> Open WebUI search endpoint -> fetch the pages
           (GitHub through its API, PDFs through local pdftotext) -> the page texts go to the
           model as numbered sources.
  --url    deep mode over the given pages only, no search.

Config from project-root .env: OWUI_BASE_URL, OWUI_API_KEY.
Never send params.function_calling="native": the models are set to "legacy", which is what makes
Open WebUI run the search itself (with "native" qwen4 says it has no internet, gpt-oss returns nothing).

Usage:
  python3 tools/ask_web.py "What is the latest ComfyUI release?"
  python3 tools/ask_web.py -f question.txt -o answer.md
  python3 tools/ask_web.py "question" --query "search query 1" --query "search query 2"
  python3 tools/ask_web.py "question" --url https://example.com/page --url https://...
  python3 tools/ask_web.py "question" --deep
  python3 tools/ask_web.py --health

Model: qwen4 by default. gpt-oss-20b only on request (-m gpt-oss-20b): in tests it invented a
version number although the sources were in its context, so its answers are marked as a draft.

(c) 2026 WebFlyer.us + Claude AI (CLD) - dev tooling, not shipped to the storefront.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urlparse

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "qwen4"
UNRELIABLE_MODELS = ("gpt-oss",)        # prefix match; answers are flagged as a draft
NOT_FOUND = "NOT_FOUND"
FETCH_TIMEOUT = 20                      # seconds per page
PAGE_CHARS = 30000                      # text kept per page
PDF_CHARS = 80000                       # text kept per PDF (datasheet tables sit deep in the file)
MAX_PAGES = 6
SKIP_HOSTS = ("youtube.com", "youtu.be", "facebook.com", "instagram.com", "tiktok.com",
              "x.com", "twitter.com", "linkedin.com", "pinterest.com")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")

ANSWER_RULES = (
    "Answer ONLY from the provided sources / web search results. Cite the source number in square "
    "brackets after every fact, e.g. [2]. Do not use your own memory for facts, numbers, versions, "
    "dates, prices or specifications. If the sources do not contain the answer, reply with the single "
    "line " + NOT_FOUND + " followed by one short sentence on what the sources did contain. "
    "Answer in the language of the question."
)


# ---------- env + HTTP ----------
def load_env():
    env = {}
    try:
        for line in (ROOT / ".env").read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    except OSError as e:
        sys.exit(f"ask_web: cannot read {ROOT / '.env'}: {e.strerror}")
    for k in ("OWUI_BASE_URL", "OWUI_API_KEY"):
        if not env.get(k):
            sys.exit(f"ask_web: {k} missing in .env")
    return env["OWUI_BASE_URL"].rstrip("/"), env["OWUI_API_KEY"]


class Owui:
    def __init__(self, base, key):
        self.base, self.s = base, requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {key}", "Content-Type": "application/json"})

    def req(self, method, path, payload=None, timeout=600):
        try:
            r = self.s.request(method, self.base + path, json=payload, timeout=timeout)
        except requests.RequestException as e:
            sys.exit(f"ask_web: Open WebUI unreachable ({self.base}{path}): {e}")
        if r.status_code != 200:
            sys.exit(f"ask_web: HTTP {r.status_code} on {path}: {r.text[:400]}")
        try:
            return r.json()
        except ValueError:
            sys.exit(f"ask_web: non-JSON reply on {path}: {r.text[:200]}")

    def chat(self, model, messages, web=False, max_tokens=8192):
        payload = {"model": model, "stream": False, "messages": messages, "max_tokens": max_tokens}
        if web:
            payload["features"] = {"web_search": True}
        d = self.req("POST", "/api/chat/completions", payload)
        if "choices" not in d:
            sys.exit(f"ask_web: unexpected chat reply: {json.dumps(d)[:400]}")
        msg = d["choices"][0].get("message") or {}
        return (msg.get("content") or "").strip(), d

    def search(self, queries):
        d = self.req("POST", "/api/v1/retrieval/process/web/search", {"queries": queries}, timeout=180)
        return d.get("items") or []


# ---------- page fetching ----------
class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "template", "iframe"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article",
             "table", "ul", "ol", "dd", "dt", "pre", "blockquote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.title, self._in_title = [], 0, "", False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def html_to_text(raw):
    p = _Text()
    try:
        p.feed(raw)
        p.close()
    except Exception:            # broken markup: keep what was parsed
        pass
    text = "".join(p.out)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return p.title.strip(), text.strip()


def github_api(url):
    """github.com/<owner>/<repo>[/releases...] -> text from the GitHub API (the HTML pages are JS-rendered)."""
    parts = [x for x in urlparse(url).path.split("/") if x]
    if len(parts) < 2:
        return None
    owner, repo = parts[0], parts[1]
    h = {"User-Agent": "ask-web", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{owner}/{repo}"
    if len(parts) >= 3 and parts[2] == "releases":
        if len(parts) >= 5 and parts[3] == "tag":
            r = requests.get(f"{api}/releases/tags/{parts[4]}", headers=h, timeout=FETCH_TIMEOUT)
            rels = [r.json()] if r.status_code == 200 else []
        else:
            r = requests.get(f"{api}/releases?per_page=5", headers=h, timeout=FETCH_TIMEOUT)
            rels = r.json() if r.status_code == 200 else []
        if not rels:
            return None
        lines = [f"GitHub releases of {owner}/{repo}, newest first (from the GitHub API):"]
        for x in rels:
            lines.append(f"\n## {x.get('tag_name')} - {x.get('name') or ''} - published {x.get('published_at')}"
                         f"{' (pre-release)' if x.get('prerelease') else ''}\n{x.get('html_url')}\n"
                         f"{(x.get('body') or '')[:3000]}")
        return f"{owner}/{repo} releases", "\n".join(lines)
    if len(parts) == 2:
        r = requests.get(f"{api}/readme", headers={**h, "Accept": "application/vnd.github.raw"},
                         timeout=FETCH_TIMEOUT)
        if r.status_code == 200:
            return f"{owner}/{repo} README", r.text
    return None


def pdf_to_text(data):
    """PDF bytes -> text via local pdftotext (poppler-utils); '' when it fails."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        try:
            p = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return ""
    text = p.stdout.decode("utf-8", "replace")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def fetch(url):
    """-> dict(url, title, text, ok, note). PDFs are converted with pdftotext."""
    try:
        if urlparse(url).hostname in ("github.com", "www.github.com"):
            g = github_api(url)
            if g:
                return {"url": url, "title": g[0], "text": g[1][:PAGE_CHARS], "ok": True, "note": "github api"}
        r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "en,uk;q=0.8,ru;q=0.7"},
                         timeout=FETCH_TIMEOUT)
        if r.status_code != 200:
            return {"url": url, "title": "", "text": "", "ok": False, "note": f"HTTP {r.status_code}"}
        ctype = r.headers.get("content-type", "")
        if "pdf" in ctype.lower() or r.content[:5] == b"%PDF-":
            text = pdf_to_text(r.content)
            if len(text) < 300:
                return {"url": url, "title": "", "text": text, "ok": False, "note": "pdf without text layer"}
            return {"url": url, "title": "", "text": text[:PDF_CHARS], "ok": True, "note": "pdf"}
        if "html" not in ctype and "text" not in ctype:
            return {"url": url, "title": "", "text": "", "ok": False, "note": f"not text ({ctype[:40]})"}
        if not r.encoding or r.encoding.lower() == "iso-8859-1":
            r.encoding = r.apparent_encoding
        title, text = html_to_text(r.text) if "html" in ctype else ("", r.text)
        if len(text) < 300:
            return {"url": url, "title": title, "text": text, "ok": False, "note": "almost empty (JS page?)"}
        return {"url": url, "title": title, "text": text[:PAGE_CHARS], "ok": True, "note": ""}
    except requests.RequestException as e:
        return {"url": url, "title": "", "text": "", "ok": False, "note": type(e).__name__}


def skip_url(url):
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in SKIP_HOSTS)


# ---------- modes ----------
def make_queries(api, model, question):
    prompt = ("Write 3 short web search queries that would find the answer to the question below. "
              "Mix English and the language of the question when useful. Reply with a JSON array of "
              "strings only.\n\nQuestion:\n" + question)
    text, _ = api.chat(model, [{"role": "user", "content": prompt}], max_tokens=2048)
    m = re.search(r"\[.*\]", text, re.S)
    try:
        qs = [q.strip() for q in json.loads(m.group(0)) if isinstance(q, str) and q.strip()] if m else []
    except ValueError:
        qs = []
    return qs[:3] or [question[:200]]


def web_mode(api, model, question):
    msgs = [{"role": "system", "content": ANSWER_RULES}, {"role": "user", "content": question}]
    text, d = api.chat(model, msgs, web=True)
    urls = []
    for s in d.get("sources") or []:
        for m in s.get("metadata") or []:
            u = m.get("source")
            if u and u.startswith("http") and u not in urls:
                urls.append(u)
    return text, [{"url": u, "ok": True, "note": "open webui search"} for u in urls]


def deep_mode(api, model, question, queries, urls):
    snippets = {}
    if not urls:
        queries = queries or make_queries(api, model, question)
        print(f"[ask_web] queries: {queries}", file=sys.stderr)
        for it in api.search(queries):
            u = it.get("link")
            if u and u not in snippets and not skip_url(u):
                snippets[u] = f"{it.get('title', '')}\n{it.get('snippet', '')}".strip()
        urls = list(snippets)[:MAX_PAGES]
    if not urls:
        return NOT_FOUND + " (search returned no usable links)", []
    with ThreadPoolExecutor(max_workers=6) as ex:
        pages = list(ex.map(fetch, urls))
    blocks = []
    for i, p in enumerate(pages, 1):
        body = p["text"] if p["ok"] else (snippets.get(p["url"]) or p["text"])
        if not p["ok"] and snippets.get(p["url"]):
            p["note"] = (p["note"] + "; search snippet only").lstrip("; ")
        blocks.append(f"[{i}] {p['url']}\n{p.get('title') or ''}\n{body or '(no text)'}")
    prompt = (question + "\n\n=== SOURCES ===\n\n" + "\n\n----------\n\n".join(blocks))
    text, _ = api.chat(model, [{"role": "system", "content": ANSWER_RULES}, {"role": "user", "content": prompt}])
    return text, pages


def format_sources(sources):
    if not sources:
        return "Sources: none"
    lines = ["Sources:"]
    for i, s in enumerate(sources, 1):
        flag = "" if s.get("ok") else "  [NOT LOADED]"
        note = f"  ({s['note']})" if s.get("note") else ""
        lines.append(f"[{i}] {s['url']}{note}{flag}")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="Answer a question from the web via Open WebUI on the Spark")
    p.add_argument("question", nargs="?", help='question text, or "-" for stdin')
    p.add_argument("-f", "--file", action="append", default=[], help="prepend file content (repeatable)")
    p.add_argument("-o", "--out", help="write the answer to this file instead of stdout")
    p.add_argument("-m", "--model", default=DEFAULT_MODEL)
    p.add_argument("--query", action="append", default=[], help="own search query (repeatable), implies --deep")
    p.add_argument("--url", action="append", default=[], help="read these pages, no search (repeatable)")
    p.add_argument("--deep", action="store_true", help="fetch the pages with the script")
    p.add_argument("--no-deep", action="store_true", help="no automatic deep retry on NOT_FOUND")
    p.add_argument("--health", action="store_true")
    a = p.parse_args()
    api = Owui(*load_env())

    if a.health:
        models = [m["id"] for m in api.req("GET", "/api/models", timeout=15).get("data", [])]
        items = api.search(["DuckDuckGo"])
        print("ok", api.base, "models:", models, "| search results:", len(items))
        return
    if not a.question and not a.file:
        p.error("question is required")

    parts = [f"--- {f} ---\n{pathlib.Path(f).read_text(errors='replace')}" for f in a.file]
    if a.question:
        parts.append(sys.stdin.read() if a.question == "-" else a.question)
    question = "\n\n".join(parts).strip()

    t0, mode = time.time(), "web"
    if a.url or a.query or a.deep:
        mode = "deep"
        text, sources = deep_mode(api, a.model, question, a.query, a.url)
    else:
        text, sources = web_mode(api, a.model, question)
        if text.startswith(NOT_FOUND) and not a.no_deep:
            print(f"[ask_web] web mode: {NOT_FOUND}, retrying in deep mode", file=sys.stderr)
            mode = "web->deep"
            text, sources = deep_mode(api, a.model, question, [], [])

    if not text:
        text = "(empty answer from the model)"
    head = ""
    if a.model.startswith(UNRELIABLE_MODELS):
        head = f"[DRAFT: {a.model} is known to invent facts; check every number against the sources]\n\n"
    out = f"{head}{text}\n\n{format_sources(sources)}\n"
    if a.out:
        pathlib.Path(a.out).write_text(out)
        print(f"[ask_web] written {a.out}", file=sys.stderr)
    else:
        print(out)
    loaded = sum(1 for s in sources if s.get("ok"))
    print(f"[ask_web {a.model}, mode={mode}, sources {loaded}/{len(sources)} loaded, "
          f"{time.time() - t0:.0f}s, not_found={text.startswith(NOT_FOUND)}]", file=sys.stderr)


if __name__ == "__main__":
    main()
