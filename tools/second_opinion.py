#!/usr/bin/env python3
"""
Second-opinion code reviewer — fans a proposed code change / solution out to a
diverse panel of external LLMs (NVIDIA Developer API + Google Vertex Gemini) and
collects each model's verdict.

Every model is asked to: critique itself, do a dry run on concrete numbers, and
fix any errors it finds ("раскритикуй себя, сделай холостой прогон, исправь ошибки").

Keys are read from the project-root .env (NVIDIA_API, VERTEX_SA_JSON) — never
hard-coded, never committed.

The check must not slow the work down (user rule 2026-10-28): NVIDIA models run in
parallel, a model that fails or hangs for NVIDIA_TIMEOUT seconds is dropped (no retry).
When every NVIDIA model failed, the 1min.AI panel (tools/onemin_review.py) is queried, and
only if it fails too, Vertex Gemini (standing user permission 2026-10-28 for the NVIDIA-down
case). WebFlyer+CLD 2026-11-28: 1min.AI level added before Gemini; was NVIDIA -> Gemini.

WebFlyer+CLD 2026-12-08 (owner): browser panel added IN ADDITION to NVIDIA - AI Studio, ChatGPT (both in
Temporary chat) and Grok tabs in Chromium on VM 111 (tools/browser_panel.py), run in parallel with NVIDIA.
Skipped with --no-browser or when --models is given. Owner 2026-12-08: only NVIDIA + these 3 models may
be used, so the automatic 1min.AI / Vertex fallback described above is REMOVED; Vertex only via --gemini.

Usage:
    python3 tools/second_opinion.py <code_file> [--context "<file with context>"]
    cat snippet.php | python3 tools/second_opinion.py - --context ctx.txt
    python3 tools/second_opinion.py code.php --models nvidia/nemotron-3-ultra-550b-a55b,gemini-3.5-flash

(c) 2026 WebFlyer.us + Claude AI (CLD) — dev tooling, not shipped to the storefront.
"""
# WebFlyer+CLD 2026-11-28: added "re" for VERDICT_RE (was: import os, sys, json, time, base64, argparse).
import os, re, sys, json, time, base64, argparse
import urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor

ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")

# WebFlyer+CLD 2026-11-28: a verdict counts only from a line that STARTS with VERDICT; the last such
# line wins. Was: substring "CHANGES_NEEDED"/"APPROVE" anywhere in the reply, so reasoning dumps that
# only quoted the template ("output VERDICT: APPROVE | CHANGES_NEEDED") were tallied as votes.
VERDICT_RE = re.compile(r"^\W*VERDICT\W*\s*(APPROVE|CHANGES_NEEDED)\b", re.I | re.M)

# WebFlyer+CLD 2026-10-28: was 90 s with a second attempt (sequential panel = up to ~9 min
# when NVIDIA hangs); user rule: a model that fails or hangs for 60 s is dropped.
# WebFlyer+CLD 2026-11-29: was 60; owner: "increase the time limit in the panels, otherwise they
# do not make it" (Ultra, gpt-6.2-sol, kimi timed out at exactly 60 s on the cut-over review).
# Models still run in parallel with no retry, so the panel waits at most this long.
# WebFlyer+CLD 2026-12-07: was 180; owner: 300 (step-5-preview / minimax-m3.1-flash need 110-190 s).
NVIDIA_TIMEOUT = 300

# --- default panel: top-3 NVIDIA, one per lab (NVIDIA / Meta / Google) ---
# Trimmed 2026-07-23 to the 3 best on the real review task, to avoid wasted calls:
#   deepseek-v4-pro          — deepest, most reliable (best issue-finding)
#   minimax-m3               — independent depth (slow ~67s but reliable)
#   nemotron-3-super-120b    — fast (~21s), reliable, correct
# Dropped: openai/gpt-oss-120b (slowest at probe time), and
#   meta/llama-4-maverick-17b-128e + z-ai/glm-5.2 — both TIMED OUT on the full review
#   prompt (wasted calls) despite being fast on the short arithmetic probe.
# Re-probed 2026-10-21: the whole previous panel is dead — deepseek-v4-pro and minimax-m3
#   return 410 (end of life), nemotron-3-super-120b returns 404 (unlinked). New panel, one
#   per lab, all correct on the arithmetic probe AND on the full review prompt (seeded bug):
#   nemotron-3-ultra-550b    — fastest (~16s review), deepest trace, exact fix
#   muse-glimmer-30b (Meta)  — ~57s, correct verdict + fix
#   diffusiongemma-26b (Google) — 1-64s, correct verdict + thorough fix
# Excluded 2026-10-21: z-ai/glm-5.3, stepfun step-5-preview (timed out on the review
#   prompt); glm-5.3-flash (correct but ~129s > 90s call timeout);
#   deepseek-v4.1-flash, gemma-4-31b (timed out even on the probe);
#   poolside/laguna-xs-2.1 (wrong math); kimi-k2.6, mistral-large*, nemotron-ultra-253b (404).
#   Reserve (live + correct): openai/gpt-oss-20b (~77s), nvidia/nemotron-3.5-super-vl-120b-a12b,
#   nemotron-3.5-lightning, z-ai/glm-5.3-flash (needs a ~240s timeout).
# User rule 2026-10-28: Nemotron Ultra must stay in the NVIDIA panel.
# Re-probed 2026-11-26 (WebFlyer+CLD): the NVIDIA catalog shrank to 30 ids and the panel was
#   dead 2/3 — meta/muse-glimmer-30b and google/diffusiongemma-26b-a4b-it are gone from
#   /v1/models (410 end-of-life); only nemotron-3-ultra-550b-a55b survived. Every chat
#   candidate was probed twice: short arithmetic probe AND the real REVIEW_TEMPLATE prompt
#   (seeded per-unit rounding bug), because a model fast on the probe can still blow the 60 s
#   review timeout (Ultra did exactly that on the first review run).
#   Added: nemotron-3.5-lightning-30b-a3b (42.2 s review, CHANGES_NEEDED + correct 981.18),
#          nemotron-3-nano-omni-30b-a3b-reasoning (31.6 s review, CHANGES_NEEDED + correct).
#   Dropped: muse-glimmer-30b, diffusiongemma-26b-a4b-it (no longer in the catalog).
#   Excluded 2026-11-26: mistralai/mistral-large-4-1t-a52b (70.7 s) and stepfun-ai/step-5-preview
#     (66.1 s) — both correct but over NVIDIA_TIMEOUT; moonshotai/kimi-k3.1-pro and
#     z-ai/glm-5.3-flash (no answer in 150 s); nvidia/nemotron-3.5-bolt-e4b (987.11/987.11),
#     poolside/laguna-xs-2.1 (980.44/980.45), nvidia/ising-calibration-1.5-31b (982.98/982.98)
#     — all WRONG math; google/gemma-3-12b-it, gemma-3-4b-it, nvidia/cosmos-reason2-8b,
#     bigcode/starcoder2-15b (404, not linked to this account).
#   Reserve: nvidia/nemotron-3.5-super-vl-120b-a12b (correct, but 55.5 s review = only 4.5 s
#     margin, so it is a liability in the live panel); minimaxai/minimax-m3.1-flash (correct
#     at 23 s on the probe, but returns 503 "content safety screening unavailable" on 2 of 3 calls).
#   NOTE: the panel is single-vendor on purpose — this account has no non-NVIDIA chat model that
#   is simultaneously linked, arithmetically correct and under 60 s on the review prompt.
# WebFlyer+CLD 2026-12-07: owner "add other models"; timeout is 180 s now, so re-probed (probe + real review):
#   added nemotron-3.5-super-vl-120b-a12b (9 s probe, 35 s review, real issues) and
#   minimax-m3.1-flash (57 s probe, 156 s review, only non-NVIDIA vendor alive; no 503 today).
#   Excluded: step-5-preview, glm-5.3-flash, inkling-2-small (correct probe, review > 180 s);
#   mistral-large-4 (probe > 180 s); kimi-k3.1-pro (503 twice); pplx-decider-v1.3 (404).
# WebFlyer+CLD 2026-12-07 (owner): removed nemotron-3.5-lightning-30b-a3b (echoes the template, no verdict);
#   added stepfun-ai/step-5-preview (owner: it works for him; 148 s on the review prompt with a 600 s limit).
NVIDIA_PANEL = [
    "nvidia/nemotron-3-ultra-550b-a55b",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
    # WebFlyer+CLD 2026-12-07 (owner): removed minimaxai/minimax-m3.1-flash (274 s, never reaches VERDICT even at 8000 tokens).
    "stepfun-ai/step-5-preview",
]
# Vertex Gemini is OPT-IN ONLY (policy 2026-07-23): never queried by default, only when
# the operator passes --gemini (or names a gemini-* model in --models) with explicit
# per-run permission from the user. Do NOT add it back to the default panel.
# Exception (user 2026-10-28): automatic fallback when every NVIDIA model failed.
# WebFlyer+CLD 2026-12-08: that exception is REVOKED (owner: only NVIDIA + 3 main models on VM 111).
VERTEX_PANEL = ["gemini-3.5-flash"]

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

REVIEW_TEMPLATE = """You are a senior PHP / OpenCart 3 engineer giving an independent SECOND OPINION
on a proposed code change for a live e-commerce shop. Money math must be exact.

=== CONTEXT ===
{context}

=== PROPOSED CODE / SOLUTION ===
{code}

=== YOUR TASK ===
Work strictly in this order and show it:
1. Analyse whether the code is correct, safe and complete for the stated goal.
2. CRITIQUE YOURSELF ("раскритикуй себя"): challenge your own first reading, name what
   you may have overlooked (edge cases, rounding, tax, multi-item carts, nulls).
3. DRY RUN ("сделай холостой прогон"): trace the code line by line on the concrete
   numbers in the context, writing out every intermediate value.
4. FIX ERRORS ("исправь ошибки"): if anything is wrong, give the corrected snippet.

Reply in EXACTLY this structure, terse:
VERDICT: APPROVE | CHANGES_NEEDED
DRY_RUN: <step-by-step trace with numbers>
ISSUES: <numbered list, or "none">
FIX: <corrected code, or "none">
"""


def load_env(path):
    env = {}
    if not os.path.exists(path):
        return env
    for line in open(path):
        line = line.rstrip("\n")
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v
    return env


# ---------- NVIDIA ----------
def nvidia_call(key, model, prompt, timeout=NVIDIA_TIMEOUT):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        # WebFlyer+CLD 2026-12-07: was 4096; owner: 8000 (step-5 / minimax ran out mid-reasoning, no VERDICT).
        "max_tokens": 8000,
    }).encode()
    req = urllib.request.Request(NVIDIA_URL, data=body, headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    t0 = time.time()
    # WebFlyer+CLD 2026-10-28: was up to 2 attempts (retry on 503 / read-timeout);
    # now one attempt — a failed or hung model is dropped (user rule).
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        return {"ok": False, "err": "HTTP %s %s" % (e.code, e.read().decode()[:120]), "dt": time.time()-t0}
    except Exception as e:
        return {"ok": False, "err": str(e)[:140], "dt": time.time()-t0}
    msg = d.get("choices", [{}])[0].get("message", {})
    text = (msg.get("content") or "").strip() or (msg.get("reasoning_content") or "").strip()
    return {"ok": True, "text": text, "dt": time.time()-t0}


# ---------- Vertex ----------
def _b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=")

def vertex_token(sa):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    now = int(time.time())
    header = {"alg": "RS256", "typ": "JWT"}
    claims = {
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/cloud-platform",
        "aud": sa["token_uri"], "iat": now, "exp": now + 3600,
    }
    si = _b64u(json.dumps(header).encode()) + b"." + _b64u(json.dumps(claims).encode())
    pk = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = pk.sign(si, padding.PKCS1v15(), hashes.SHA256())
    assertion = (si + b"." + _b64u(sig)).decode()
    data = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": assertion,
    }).encode()
    req = urllib.request.Request(sa["token_uri"], data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"]

# WebFlyer+CLD 2026-11-29: default timeout was 90; raised with the NVIDIA limit (owner request).
def vertex_call(token, project, model, prompt, timeout=180):
    url = ("https://aiplatform.googleapis.com/v1/projects/%s/locations/global/"
           "publishers/google/models/%s:generateContent" % (project, model))
    body = json.dumps({
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        # thinkingBudget 0 keeps the whole budget for the visible answer (otherwise
        # gemini-3.x spends tokens on hidden reasoning and the reply gets truncated).
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 8192,
                             "thinkingConfig": {"thinkingBudget": 0}},
    }).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        return {"ok": False, "err": "HTTP %s %s" % (e.code, e.read().decode()[:120]), "dt": time.time()-t0}
    except Exception as e:
        return {"ok": False, "err": str(e)[:140], "dt": time.time()-t0}
    try:
        text = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]).strip()
    except Exception:
        text = "(empty / " + json.dumps(d)[:160] + ")"
    return {"ok": True, "text": text, "dt": time.time()-t0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("code_file", help="file with the proposed code/solution, or '-' for stdin")
    ap.add_argument("--context", default="", help="path to a file with review context")
    ap.add_argument("--models", default="", help="comma-separated override of the panel")
    ap.add_argument("--gemini", action="store_true",
                    help="ALSO query Vertex Gemini — opt-in, requires the user's explicit "
                         "per-run permission (off by default)")
    # WebFlyer+CLD 2026-12-08: new flag for the browser panel (VM 111 Chromium tabs), on by default.
    ap.add_argument("--no-browser", action="store_true",
                    help="skip the browser panel (AI Studio / ChatGPT / Grok on VM 111)")
    args = ap.parse_args()

    code = sys.stdin.read() if args.code_file == "-" else open(args.code_file).read()
    context = open(args.context).read() if args.context else "(no extra context provided)"
    prompt = REVIEW_TEMPLATE.format(context=context, code=code)

    env = load_env(ENV_PATH)
    nvidia_key = env.get("NVIDIA_API", "")
    sa = json.loads(env["VERTEX_SA_JSON"]) if env.get("VERTEX_SA_JSON") else None

    if args.models:
        # explicit override — naming a gemini-* model here counts as opt-in permission
        nv_models = [m for m in args.models.split(",") if not m.startswith("gemini")]
        vx_models = [m for m in args.models.split(",") if m.startswith("gemini")]
    else:
        nv_models = NVIDIA_PANEL
        vx_models = VERTEX_PANEL if args.gemini else []   # Gemini opt-in only
    # WebFlyer+CLD 2026-12-08: browser panel in addition to NVIDIA; --models means "exactly these models".
    use_browser = not args.no_browser and not args.models

    # WebFlyer+CLD 2026-12-08: header mentions the browser panel. Was: "%d Vertex + %d NVIDIA model(s)".
    print("Second opinion — %d Vertex + %d NVIDIA model(s)%s\n" % (
        len(vx_models), len(nv_models), " + browser panel (VM 111)" if use_browser else ""))
    approve = changes = unclear = failed = 0

    # WebFlyer+CLD 2026-11-28: was substring search (see VERDICT_RE); a reply without a verdict line
    # is now counted as NO_VERDICT instead of being guessed.
    def tally(text):
        nonlocal approve, changes, unclear
        v = VERDICT_RE.findall(text)
        if not v: unclear += 1
        elif v[-1].upper() == "APPROVE": approve += 1
        else: changes += 1

    def report(source, m, r):
        nonlocal failed
        print("=" * 100)
        print("[%s] %s" % (source, m))
        if r["ok"]:
            print("  (%.1fs)" % r["dt"]); print(r["text"]); tally(r["text"])
        else:
            print("  FAIL: %s" % r["err"]); failed += 1
        sys.stdout.flush()

    def run_vertex(models):
        if not sa:
            print("Vertex skipped: VERTEX_SA_JSON missing in .env"); return
        token = vertex_token(sa)
        for m in models:
            report("VERTEX", m, vertex_call(token, sa["project_id"], m, prompt))

    # WebFlyer+CLD 2026-12-08: removed run_onemin() (1min.AI fallback level, added 2026-11-28);
    # owner 2026-12-08: only NVIDIA + the 3 main models on VM 111 may be used.

    # WebFlyer+CLD 2026-12-08: the browser panel starts first in its own thread and is collected after
    # NVIDIA, so it adds no wall time beyond the slowest model. browser_panel.run() never raises
    # (VM down / tab closed / logged out = FAIL rows); the try only guards the import.
    browser_pool = browser_job = None
    if use_browser:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # works under python3 -I too
            import browser_panel
            browser_pool = ThreadPoolExecutor(max_workers=1)
            browser_job = browser_pool.submit(browser_panel.run, prompt)
        except Exception as e:
            print("Browser panel skipped: %s: %s" % (type(e).__name__, e))

    # Vertex Gemini goes FIRST when opted in (--gemini): best quality/speed on review.
    if vx_models:
        run_vertex(vx_models)

    # WebFlyer+CLD 2026-10-28: NVIDIA models now run in parallel (was sequential), so the
    # whole NVIDIA part takes at most NVIDIA_TIMEOUT seconds; output keeps the panel order.
    nv_ok = False
    if nv_models:
        with ThreadPoolExecutor(max_workers=len(nv_models)) as pool:
            results = list(pool.map(lambda m: nvidia_call(nvidia_key, m, prompt), nv_models))
        for m, r in zip(nv_models, results):
            report("NVIDIA", m, r)
            nv_ok = nv_ok or r["ok"]

    # WebFlyer+CLD 2026-12-08: browser panel results (each web model is one row, tallied like NVIDIA).
    if browser_job:
        for m, r in browser_job.result():
            report("BROWSER", m, r)
        browser_pool.shutdown()

    # WebFlyer+CLD 2026-12-08: removed the automatic fallback "all NVIDIA failed -> 1min.AI -> Vertex"
    # (2026-10-28 / 2026-11-28). Owner 2026-12-08: only NVIDIA + the 3 main models on VM 111 may be used,
    # so a run where nothing answered just says so. Vertex stays reachable only via explicit --gemini.
    if not (approve or changes or unclear):
        print("=" * 100)
        print("No model answered (NVIDIA and browser panel failed) - no fallback by owner rule 2026-12-08")

    # WebFlyer+CLD 2026-11-28: added NO_VERDICT (was: APPROVE / CHANGES_NEEDED / FAILED only).
    print("=" * 100)
    print("PANEL: APPROVE=%d  CHANGES_NEEDED=%d  NO_VERDICT=%d  FAILED=%d" % (approve, changes, unclear, failed))


if __name__ == "__main__":
    main()
