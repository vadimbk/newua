#!/usr/bin/env python3
"""
ChatPlayground review (owner 2026-12-08: separate skill, NOT part of the second_opinion panel).

Sends the review prompt to ChatPlayground (web.chatplayground.ai, the "ChatPlayground AI" app in Chromium on
VM 111) with "Send to every model": every model panel set in that window answers (4 on 2026-12-08: GLM 5.3
Flash, MiniMax M3, MiMo 2.6 Pro, DeepSeek V4.1 Flash). Same review contract as second_opinion.py
(REVIEW_TEMPLATE) and the same CDP transport as tools/browser_panel.py (ssh unix-socket forward, Chromium
started on the VM when it is not running).

Every run: reload the page (an unsaved chat is dropped on reload; "Reset chats" does NOT clear it) ->
if a saved chat came back, "Reset chats" + confirm -> "Don't save this chat" switched on (owner 2026-12-08;
the prompt is NOT sent unless it is on and the chat is empty) -> prompt -> wait until "Stop all models" is
gone, no panel is busy and every panel has an answer that stays unchanged.

Usage:
    python3 tools/chatplayground_review.py <code_file> [--context ctx.txt]
    cat fix.php | python3 tools/chatplayground_review.py - --context ctx.txt
    python3 tools/chatplayground_review.py --ask "free question"     # raw text, no review template

(c) 2026 WebFlyer.us + Claude AI (CLD) - dev tooling, not shipped to the storefront.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works under python3 -I too
import browser_panel
from second_opinion import REVIEW_TEMPLATE, VERDICT_RE

DONT_SAVE = 'document.querySelector("button[aria-label=\\"Don\'t save this chat\\"]")'

CHATPLAYGROUND = {
    "name": "CHATPLAYGROUND",
    "tab": "web.chatplayground.ai",
    "new": "https://web.chatplayground.ai/",       # reload = fresh chat when "Don't save" was on
    "input": 'document.querySelector("textarea")',
    # "done" (no Stop button, no busy panel) is reliable; a model that spent all tokens on reasoning
    # (DeepSeek V4.1 Flash, 2026-12-08) ends with no visible text -> FAIL row instead of waiting for the timeout.
    "empty_ok": True,
    # Reload resets "Don't save" to off. A saved chat may come back after reload: clear it with "Reset chats"
    # (alertdialog "Start fresh in every panel?" -> its own "Reset chats"; works only for saved chats), then
    # switch "Don't save this chat" on.
    "setup": '(async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));'
             'if(document.querySelector("article")){'
             'const b=document.querySelector("button[aria-label=\'Reset chats\']");if(b&&!b.disabled)b.click();'
             'for(let i=0;i<40&&document.querySelector("article");i++){await sleep(250);'
             'const d=document.querySelector("[role=alertdialog]");'
             'const ok=d&&[...d.querySelectorAll("button")].find(x=>x.innerText.trim()==="Reset chats");'
             'if(ok)ok.click()}}'
             'const s=%s;if(s&&s.getAttribute("aria-pressed")!=="true")s.click();return true})()' % DONT_SAVE,
    "guard": '(()=>{const b=%s;return !!b&&b.getAttribute("aria-pressed")==="true"'
             '&&!document.querySelector("article")})()' % DONT_SAVE,
    "guard_err": "\"Don't save this chat\" is off or the old chat is still shown",
    "send": '(()=>{const b=document.querySelector("button[aria-label=\'Send to every model\']");'
            'if(!b||b.disabled)return false;b.click();return true})()',
    "done": '(()=>{const s=[...document.querySelectorAll("section[data-panel-id]")];'
            'const stop=[...document.querySelectorAll("button")].some(b=>b.getAttribute("aria-label")==="Stop all models");'
            'return s.length>0&&!stop&&s.every(x=>!x.querySelector("[aria-busy=true]")'
            '&&x.querySelector("article[aria-label$=\' answer\']"))})()',
    # One row per model panel; prose keeps "\n" inside <p> under white-space:normal, so pre-wrap first.
    "answers": '[...document.querySelectorAll("section[data-panel-id]")].map(s=>{'
               'const a=[...s.querySelectorAll("article[aria-label$=\' answer\']")].pop();'
               'const p=a&&(a.querySelector("[data-slot=prose]")||a);'
               'if(p)p.querySelectorAll("p,li").forEach(e=>e.style.whiteSpace="pre-wrap");'
               'return [s.getAttribute("aria-label")||"model",p?p.innerText.trim():""]})',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code_file", nargs="?", help="file with the proposed code/solution, or '-' for stdin")
    ap.add_argument("--context", default="", help="path to a file with review context")
    ap.add_argument("--ask", default="", help="send this text as is (no review template)")
    args = ap.parse_args()

    if args.ask:
        prompt = args.ask
    elif args.code_file:
        code = sys.stdin.read() if args.code_file == "-" else open(args.code_file).read()
        context = open(args.context).read() if args.context else "(no extra context provided)"
        prompt = REVIEW_TEMPLATE.format(context=context, code=code)
    else:
        ap.error("give a code file or --ask")

    print("ChatPlayground review - every model panel in the window (VM 111)\n")
    try:
        with browser_panel.Tunnel() as tunnel:
            browser_panel.ensure_browser(tunnel)
            rows = browser_panel.run_site(tunnel, CHATPLAYGROUND, prompt)
    except Exception as e:
        rows = [("CHATPLAYGROUND", {"ok": False, "err": "%s: %s" % (type(e).__name__, str(e)[:160]), "dt": 0.0})]

    approve = changes = unclear = failed = 0
    for m, r in rows:
        print("=" * 100)
        print("[%s]" % m)
        if not r["ok"]:
            print("  FAIL: %s" % r["err"]); failed += 1
            continue
        print("  (%.1fs)" % r["dt"]); print(r["text"])
        v = VERDICT_RE.findall(r["text"])
        if not v: unclear += 1
        elif v[-1].upper() == "APPROVE": approve += 1
        else: changes += 1
    print("=" * 100)
    if args.ask:
        print("ANSWERS: %d  FAILED: %d" % (approve + changes + unclear, failed))
    else:
        print("PANEL: APPROVE=%d  CHANGES_NEEDED=%d  NO_VERDICT=%d  FAILED=%d" % (approve, changes, unclear, failed))


if __name__ == "__main__":
    main()
