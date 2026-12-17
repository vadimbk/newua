#!/usr/bin/env python3
"""ask_spark.py - one prompt to the owner's local Qwen4-35B-A3B (vLLM on DGX Spark).

Config from project-root .env: SPARK_API_KEY, SPARK_BASE_URL.

Usage:
  python3 tools/ask_spark.py "question"
  cat prompt.txt | python3 tools/ask_spark.py -          # prompt from stdin
  python3 tools/ask_spark.py -f file.txt "question"      # prepend file (repeatable)
  python3 tools/ask_spark.py "q" --system "answer in Polish, terse"
  python3 tools/ask_spark.py "q" --no-think              # no reasoning, faster
  python3 tools/ask_spark.py --health
"""
import argparse
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODEL = "qwen4"


def load_env():
    env = {}
    try:
        for line in (ROOT / ".env").read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    except OSError as e:
        sys.exit(f"ask_spark: cannot read {ROOT / '.env'}: {e.strerror}")
    for k in ("SPARK_API_KEY", "SPARK_BASE_URL"):
        if not env.get(k):
            sys.exit(f"ask_spark: {k} missing in .env")
    return env["SPARK_BASE_URL"].rstrip("/"), env["SPARK_API_KEY"]


def call(url, key, path, payload=None, timeout=1800):
    req = urllib.request.Request(
        url + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"ask_spark: HTTP {e.code}: {e.read().decode(errors='replace')[:500]}")
    except urllib.error.URLError as e:
        sys.exit(f"ask_spark: endpoint unreachable ({url}): {e.reason}")


def main():
    p = argparse.ArgumentParser(description="Ask the local Qwen4 on DGX Spark")
    p.add_argument("prompt", nargs="?", help='prompt text, or "-" for stdin')
    p.add_argument("-f", "--file", action="append", default=[])
    p.add_argument("-s", "--system")
    p.add_argument("-m", "--max-tokens", type=int, default=8192)
    p.add_argument("-t", "--temperature", type=float)
    p.add_argument("--no-think", action="store_true")
    p.add_argument("--health", action="store_true")
    a = p.parse_args()
    url, key = load_env()

    if a.health:
        ids = [m["id"] for m in call(url, key, "/models", timeout=15)["data"]]
        print("ok", url, ids)
        return
    if not a.prompt:
        p.error("prompt is required")

    parts = []
    for f in a.file:
        parts.append(f"--- {f} ---\n{pathlib.Path(f).read_text(errors='replace')}")
    parts.append(sys.stdin.read() if a.prompt == "-" else a.prompt)

    msgs = [{"role": "system", "content": a.system}] if a.system else []
    msgs.append({"role": "user", "content": "\n\n".join(parts)})
    payload = {"model": MODEL, "messages": msgs, "max_tokens": a.max_tokens}
    if a.temperature is not None:
        payload["temperature"] = a.temperature
    if a.no_think:
        payload["chat_template_kwargs"] = {"enable_thinking": False}

    t0 = time.time()
    r = call(url, key, "/chat/completions", payload)
    print(r["choices"][0]["message"].get("content") or "")
    u = r.get("usage", {})
    print(
        f"[spark {MODEL}: {u.get('prompt_tokens')} in / {u.get('completion_tokens')} out, "
        f"{time.time() - t0:.1f}s, finish={r['choices'][0].get('finish_reason')}]",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
