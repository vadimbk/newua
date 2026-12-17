#!/usr/bin/env python3
"""
Ask Gemini — one-off question to Google Vertex Gemini for EXTERNAL / side questions
(general knowledge, "what does this API do", quick opinions), separate from the
multi-model code-review panel (tools/second_opinion.py).

Invoking this is itself the per-use permission to send the prompt to Google — so only
run it when the user asked for Gemini specifically. Never pipe secrets / .env contents.

Key is read from the project-root .env (gitignored): VERTEX_SA_JSON.

Usage:
    python3 tools/ask_gemini.py "your question"
    echo "long prompt" | python3 tools/ask_gemini.py -
    python3 tools/ask_gemini.py "q" --system "answer in Polish, terse"
    python3 tools/ask_gemini.py "q" --model gemini-2.5-flash --think

(c) 2026 WebFlyer.us + Claude AI (CLD) — dev tooling, not shipped to the storefront.
"""
import os, sys, json, time, base64, argparse
import urllib.request, urllib.error, urllib.parse

ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
DEFAULT_MODEL = "gemini-3.5-flash"

# Same review contract as the multi-model panel (tools/second_opinion.py), so a Gemini-only
# review is directly comparable: self-critique -> dry-run on concrete numbers -> fix errors.
REVIEW_TEMPLATE = """You are a senior PHP / OpenCart 3 engineer giving an independent review
of a proposed code change for a live e-commerce shop. Money math must be exact.

=== CONTEXT ===
{context}

=== PROPOSED CODE / SOLUTION ===
{code}

=== YOUR TASK ===
Work strictly in this order and show it:
1. Analyse whether the code is correct, safe and complete for the stated goal.
2. CRITIQUE YOURSELF ("раскритикуй себя"): challenge your own first reading, name what
   you may have overlooked (edge cases, rounding, tax, multi-item carts, nulls).
3. DRY RUN ("сделай холостой прогон"): trace the code on the concrete numbers in the
   context, writing out every intermediate value.
4. FIX ERRORS ("исправь ошибки"): if anything is wrong, give the corrected snippet.

Reply in EXACTLY this structure, terse:
VERDICT: APPROVE | CHANGES_NEEDED
DRY_RUN: <step-by-step trace with numbers>
ISSUES: <numbered list, or "none">
FIX: <corrected code, or "none">
"""


def load_env(path):
    env = {}
    for line in open(path):
        line = line.rstrip("\n")
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v
    return env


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


def ask(token, project, model, prompt, system="", think=False, timeout=120):
    url = ("https://aiplatform.googleapis.com/v1/projects/%s/locations/global/"
           "publishers/google/models/%s:generateContent" % (project, model))
    gen = {"temperature": 0.3, "maxOutputTokens": 8192}
    if not think:
        # keep the whole budget for the visible answer (gemini-3.x otherwise spends it
        # on hidden reasoning and can truncate the reply)
        gen["thinkingConfig"] = {"thinkingBudget": 0}
    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
               "generationConfig": gen}
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    dt = time.time() - t0
    try:
        text = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]).strip()
    except Exception:
        text = "(no text — raw: " + json.dumps(d)[:400] + ")"
    return text, dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("question", nargs="?", default=None,
                    help="the question, or '-' to read from stdin (omit when using --review)")
    ap.add_argument("--review", metavar="CODE_FILE",
                    help="Gemini-only code review: path to the proposed code/snippet ('-' = stdin)")
    ap.add_argument("--context", default="", help="review context file (used with --review)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="Vertex model id (default %s)" % DEFAULT_MODEL)
    ap.add_argument("--system", default="", help="optional system instruction")
    ap.add_argument("--think", action="store_true", help="allow hidden reasoning (default off)")
    args = ap.parse_args()

    if args.review:
        code = sys.stdin.read() if args.review == "-" else open(args.review).read()
        context = open(args.context).read() if args.context else "(no extra context provided)"
        prompt = REVIEW_TEMPLATE.format(context=context, code=code)
    elif args.question is not None:
        prompt = sys.stdin.read() if args.question == "-" else args.question
    else:
        ap.error("give a question, or --review CODE_FILE")

    env = load_env(ENV_PATH)
    if not env.get("VERTEX_SA_JSON"):
        sys.exit("VERTEX_SA_JSON missing from %s" % ENV_PATH)
    sa = json.loads(env["VERTEX_SA_JSON"])

    try:
        token = vertex_token(sa)
        text, dt = ask(token, sa["project_id"], args.model, prompt, args.system, args.think)
    except urllib.error.HTTPError as e:
        sys.exit("HTTP %s: %s" % (e.code, e.read().decode()[:400]))

    print("[%s]  (%.1fs)\n" % (args.model, dt))
    print(text)


if __name__ == "__main__":
    main()
