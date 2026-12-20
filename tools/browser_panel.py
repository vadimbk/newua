#!/usr/bin/env python3
"""
Browser panel for second_opinion.py - sends the review prompt to the AI web UIs open (and logged in)
in Chromium on VM 111 `deb13` and reads the answers back over the Chrome DevTools Protocol (CDP).
No API keys: the owner's browser sessions are used.

Sites (owner 2026-12-08), each = one tab found by URL, model as set in the window:
  AISTUDIO  aistudio.google.com  - runs under the account already selected in the tab (never switched by
                                   itself); on "reached your rate limit" it moves on to the next account of
                                   AISTUDIO_ACCOUNTS and resends; must be in Temporary chat mode (checked before sending)
  CHATGPT   chatgpt.com          - always opened as ?temporary-chat=true (checked before sending)
  GROK      x.com/i/grok
  ChatPlayground: not in this panel (owner 2026-12-08); separate tool tools/chatplayground_review.py.

Access path (owner approval 2026-12-08):
  Chromium runs as vadim with --user-data-dir=~/.config/chromium-ai and --remote-debugging-port=9222
  bound to 127.0.0.1 on the VM (launcher /usr/local/bin/chromium-ai). For every run this module opens
  an ssh forward from a private Unix socket (temp dir, mode 0700) to that port and closes it after the
  run. The dev key in vadim's authorized_keys is restricted to permitopen="127.0.0.1:9222", no shell.
  When CDP does not answer, Chromium is started through the Proxmox guest agent (ssh rpl, qm guest
  exec 111 /usr/local/bin/chromium-ai); a missing site tab is opened through CDP.

Usage (standalone test):
    python3 tools/browser_panel.py "Reply with exactly: PONG 42"

(c) 2026 WebFlyer.us + Claude AI (CLD) - dev tooling, not shipped to the storefront.
"""
import base64, json, os, shutil, socket, struct, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

SSH_TARGET = "vadim@10.100.0.134"      # VM 134 ukrdeb on node1 = copy of rpl VM 111 (WebFlyer+CLD 2026-12-16)
REMOTE_CDP = "127.0.0.1:9222"
PROXMOX_SSH = "node1"                     # Proxmox host alias in ~/.ssh/config
VMID = "134"
LAUNCHER = "/usr/local/bin/chromium-ai"
TIMEOUT = 300          # seconds per site, same limit as the NVIDIA panel
START_WAIT = 45        # seconds to wait for CDP after starting Chromium
POLL = 3               # seconds between completion checks
STABLE_POLLS = 2       # answer must stay unchanged this many polls after "done"
# Owner 2026-12-18: the only Google accounts allowed in AI Studio, in rotation order. A run starts on the
# account already selected in the tab and switches to the next one only after "reached your rate limit".
AISTUDIO_ACCOUNTS = ["vadim@dau.org.ua", "vadim@donetsk.biz", "vadim@donetsk.info", "private@webflyer.us",
                     "webflyer@webflyer.us", "info@bot-killer.com"]     # last two added by the owner 2026-12-20
AISTUDIO_LEVEL = "Medium"   # owner 2026-12-20: "Thinking level" for every AI Studio prompt, never High
CALL_TIMEOUT = 120     # seconds for one CDP call (the reply to one command)
TRACE = os.environ.get("BP_TRACE")      # file path: log every completion poll of run_site (debugging)


# ---------- tunnel + CDP HTTP ----------
class Tunnel:
    """ssh -L <private unix socket>:127.0.0.1:9222 for the duration of a `with` block."""

    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix="cdp-")          # mkdtemp creates it with mode 0700
        self.sock = os.path.join(self.dir, "cdp.sock")
        self.proc = subprocess.Popen(
            ["ssh", "-N", "-o", "BatchMode=yes", "-o", "ExitOnForwardFailure=yes",
             "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=30",
             "-o", "StreamLocalBindMask=0177", "-L", "%s:%s" % (self.sock, REMOTE_CDP), SSH_TARGET],
            # stderr goes to a file in the private dir: a never-read PIPE could fill up and stall ssh.
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(os.path.join(self.dir, "ssh.err"), "wb"))
        for _ in range(150):
            if os.path.exists(self.sock):
                return self
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        with open(os.path.join(self.dir, "ssh.err"), "rb") as f:
            err = f.read().decode(errors="replace")[:200] or "socket not created"
        self.__exit__()
        raise RuntimeError("ssh tunnel to %s failed: %s" % (SSH_TARGET, err.strip()))

    def __exit__(self, *a):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        shutil.rmtree(self.dir, ignore_errors=True)

    # 120 s per socket operation: Input.insertText of a ~25 KB review prompt takes ~20 s in ChatGPT's
    # editor alone and more with three tabs busy; the whole site run is still capped by TIMEOUT.
    def connect(self, timeout=120):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(self.sock)
        return s

    def http_json(self, path, method="GET"):
        s = self.connect()
        try:
            s.sendall(("%s %s HTTP/1.1\r\nHost: localhost\r\nContent-Length: 0\r\n\r\n" % (method, path)).encode())
            # The DevTools HTTP server keeps the connection open, so read exactly Content-Length bytes.
            buf = b""
            while b"\r\n\r\n" not in buf:
                c = s.recv(65536)
                if not c:
                    raise RuntimeError("CDP http: connection closed (Chromium not running?)")
                buf += c
            head, body = buf.split(b"\r\n\r\n", 1)
            size = None
            for line in head.split(b"\r\n")[1:]:
                k, _, v = line.partition(b":")
                if k.strip().lower() == b"content-length":
                    size = int(v.strip())
            if size is None:
                raise RuntimeError("CDP http: no Content-Length")
            while len(body) < size:
                c = s.recv(65536)
                if not c:
                    raise RuntimeError("CDP http: short body")
                body += c
        finally:
            s.close()
        return json.loads(body[:size])


def cdp_alive(tunnel):
    try:
        tunnel.http_json("/json/version")
        return True
    except Exception:
        return False


def ensure_browser(tunnel):
    """Start Chromium on the VM (owner 2026-12-08: open it right away when it is not running)."""
    if cdp_alive(tunnel):
        return
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", PROXMOX_SSH,
                        "sudo", "-n", "qm", "guest", "exec", VMID, "--", LAUNCHER],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError("Chromium start failed: %s" % (r.stderr or r.stdout).strip()[:200])
    t0 = time.time()
    while time.time() - t0 < START_WAIT:
        time.sleep(2)
        if cdp_alive(tunnel):
            time.sleep(5)              # let the restored tabs load
            return
    raise RuntimeError("Chromium started but CDP did not answer in %ds" % START_WAIT)


# ---------- minimal CDP websocket client ----------
class CDP:
    def __init__(self, tunnel, ws_url):
        self.s = tunnel.connect()
        path = "/" + ws_url.split("://", 1)[1].split("/", 1)[1]
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET %s HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, key)).encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            c = self.s.recv(4096)
            if not c:
                raise RuntimeError("websocket handshake: connection closed")
            buf += c
        if b" 101 " not in buf.split(b"\r\n", 1)[0]:
            raise RuntimeError("websocket handshake: " + buf[:120].decode(errors="replace"))
        self.buf = buf.split(b"\r\n\r\n", 1)[1]
        self.n = 0

    def close(self):
        try:
            self.s.close()
        except OSError:
            pass

    def _read(self, k):
        while len(self.buf) < k:
            c = self.s.recv(65536)
            if not c:
                raise RuntimeError("websocket closed")
            self.buf += c
        out, self.buf = self.buf[:k], self.buf[k:]
        return out

    def _send(self, obj, opcode=0x1):
        data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        n = len(data)
        hdr = bytearray([0x80 | opcode])
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126); hdr += struct.pack(">H", n)
        else:
            hdr.append(0x80 | 127); hdr += struct.pack(">Q", n)
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.s.sendall(bytes(hdr) + mask + masked)

    def _recv(self):
        msg = b""
        while True:
            b0, b1 = self._read(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(n)
            op = b0 & 0x0F
            if op == 8:
                raise RuntimeError("websocket closed by browser")
            if op == 9:                # ping -> pong with the same payload (RFC 6455)
                self._send(payload, opcode=0xA)
                continue
            if op == 10:
                continue
            msg += payload
            if b0 & 0x80:
                return json.loads(msg)

    def call(self, method, **params):
        self.n += 1
        self._send({"id": self.n, "method": method, "params": params})
        # Hard deadline per call: CDP events keep the socket busy, so the socket timeout alone never fires
        # when the reply is lost and the loop below could spin forever (seen 2026-12-17 with AI Studio).
        deadline = time.time() + CALL_TIMEOUT
        while True:
            if time.time() > deadline:
                raise RuntimeError("CDP %s: no reply in %ds" % (method, CALL_TIMEOUT))
            r = self._recv()
            if r.get("id") == self.n:
                if "error" in r:
                    raise RuntimeError("%s: %s" % (method, r["error"]))
                return r.get("result", {})

    def js(self, expr):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError("js: " + json.dumps(r["exceptionDetails"])[:200])
        return r.get("result", {}).get("value")


# ---------- site adapters ----------
# tab = URL substring of the tab; new = URL that opens an empty chat; input = JS returning the input
# element; setup = optional JS run on the fresh chat (tool toggles); guard = JS that must be true before sending (temporary chat mode), "true" when none;
# send = JS click returning true, or "ENTER"; done / answers = JS (answers -> [[label, text], ...]).
AISTUDIO = {
    "name": "AISTUDIO",
    "tab": "aistudio.google.com",
    # A URL without the account selector opens Google's default account (/u/0), which is another account -
    # never drop authuser here. {account} is filled by run_site from the tab's current account (owner 2026-12-18).
    "new": "https://aistudio.google.com/prompts/new_chat?authuser={account}",
    "accounts": AISTUDIO_ACCOUNTS,
    # Email of the selected account, from the avatar button "Google Account: Name (email)"; "" when not found.
    "account_js": '(()=>{for(const e of document.querySelectorAll("[aria-label*=\'Google Account\']")){'
                  'const m=(e.getAttribute("aria-label")||"").match(/\\(([^()\\s]+@[^()\\s]+)\\)/);'
                  'if(m)return m[1].toLowerCase()}return ""})()',
    # Rate-limit notice anywhere on the page except inside our own prompt (user turns).
    "rate_limit_js": '(()=>{const re=/reached your rate limit/gi;'
                     'const all=(document.body.innerText.match(re)||[]).length;'
                     'const own=[...document.querySelectorAll(".chat-turn-container.user")]'
                     '.reduce((n,e)=>n+((e.innerText||"").match(re)||[]).length,0);return all>own})()',
    "input": 'document.querySelector("textarea")',
    # "URL context" must be ON for every prompt (owner 2026-12-08, 2026-12-20). new_chat opens with it OFF and the
    # panel may render late: wait for the switch, turn it on, return true only when it shows as on.
    "setup": '(async()=>{const nap=ms=>new Promise(r=>setTimeout(r,ms));'
             'const b=()=>document.querySelector("button[aria-label=\'Browse the url context\']");'
             'const on=()=>!!b()&&b().getAttribute("aria-checked")==="true";'
             'for(let i=0;i<40&&!b();i++)await nap(250);'
             'if(b()&&!on())b().click();'
             'for(let i=0;i<20&&!on();i++)await nap(150);'
             'return on()})()',
    "setup_err": "URL context is OFF in AI Studio",
    # Read again right before sending: both settings must still be in place.
    "ready": '(()=>{const u=document.querySelector("button[aria-label=\'Browse the url context\']");'
             'const l=((document.querySelector("ms-thinking-level-setting mat-select")||{}).innerText||"").trim();'
             'return !!u&&u.getAttribute("aria-checked")==="true"&&(!l||l===%s)})()' % json.dumps(AISTUDIO_LEVEL),
    # A new chat may open with another thinking level: select AISTUDIO_LEVEL and return the level shown
    # afterwards ("" = the model has no such control). _attempt refuses to send on any other level.
    "level": AISTUDIO_LEVEL,
    "level_js": '(async want=>{const nap=ms=>new Promise(r=>setTimeout(r,ms));'
                'const sel=()=>document.querySelector("ms-thinking-level-setting mat-select");'
                'const cur=()=>((sel()||{}).innerText||"").trim();'
                'for(let i=0;i<20&&!cur();i++)await nap(250);'
                'if(!sel()||cur()===want)return cur();'
                '(sel().querySelector(".mat-mdc-select-trigger")||sel()).click();'
                'let o;for(let i=0;i<20&&!o;i++){await nap(150);'
                'o=[...document.querySelectorAll("mat-option,[role=option]")].find(e=>(e.innerText||"").trim()===want)}'
                'if(o)o.click();'
                'for(let i=0;i<20&&cur()!==want;i++)await nap(150);'
                'return cur()})',
    "guard": '!!document.querySelector("ms-incognito-mode-indicator")',
    "guard_err": "Temporary chat is OFF in AI Studio - turn it on in the tab",
    "send": '(()=>{const b=[...document.querySelectorAll("button")].find(b=>/^Run/.test((b.innerText||"").trim()));'
            'if(!b||b.disabled)return false;b.click();return true})()',
    # A thinking model first renders a separate "Thought" turn that also gets a run-time pill,
    # so the last turn counts as done only when it has visible answer text.
    "done": '(()=>{const t=[...document.querySelectorAll(".chat-turn-container.model")].pop();'
            'return !!(t&&t.querySelector(".model-run-time-pill, .turn-action-strip-meta")&&[...t.querySelectorAll("ms-text-chunk")]'
            '.some(c=>!c.closest("ms-thought-chunk")&&c.innerText.trim()))})()',
    "answers": '(()=>{const t=[...document.querySelectorAll(".chat-turn-container.model")].pop();if(!t)return [];'
               'const m=(document.querySelector("ms-model-selector, .model-selector-card")||{}).innerText||"";'
               'const parts=[...t.querySelectorAll("ms-text-chunk")].filter(c=>!c.closest("ms-thought-chunk"))'
               '.map(c=>c.innerText.trim());'
               'return [[m.split("\\n")[0].trim()||"model",parts.join("\\n\\n")]]})()',
}

CHATGPT = {
    "name": "CHATGPT",
    "tab": "chatgpt.com",
    "new": "https://chatgpt.com/?temporary-chat=true",
    "input": '[...document.querySelectorAll(".ProseMirror[contenteditable=true]")].find(e=>e.offsetParent)',
    "guard": '!!document.querySelector("button[aria-label=\'Turn off temporary chat\']")',
    "guard_err": "ChatGPT did not open in Temporary chat mode",
    "send": '(()=>{const b=document.querySelector("button[aria-label=Send]");'
            'if(!b||b.disabled)return false;b.click();return true})()',
    "done": '(()=>{const r=[...document.querySelectorAll("[data-chatgpt-assistant-response]")].pop();'
            'const b=[...document.querySelectorAll("button")].map(b=>b.getAttribute("aria-label")||"");'
            'return !!(r&&r.hasAttribute("data-final-response"))&&!b.some(x=>/^Stop/.test(x))})()',
    "answers": '(()=>{const r=[...document.querySelectorAll("[data-chatgpt-assistant-response]")].pop();if(!r)return [];'
               'const m=[...document.querySelectorAll("button[aria-label=\'Select ChatGPT model\']")]'
               '.find(b=>b.offsetParent);'
               'const c=[...r.querySelectorAll("[data-markdown-text-style=assistant-message]")];'
               'const text=(c.length?c.map(x=>x.innerText.trim()).join("\\n\\n"):r.innerText).trim();'
               'return [[m?m.innerText.trim():"model",text]]})()',
}

GROK = {
    "name": "GROK",
    "tab": "x.com/i/grok",
    "new": "https://x.com/i/grok",
    "input": 'document.querySelector("[contenteditable=true]")',
    "guard": "true",
    "guard_err": "",
    "send": "ENTER",
    "done": '(()=>{const b=[...document.querySelectorAll("button")].map(b=>b.getAttribute("aria-label")||"");'
            'return b.includes("Regenerate")&&!b.some(x=>/^Stop/.test(x))})()',
    "answers": '(()=>{const g=[...document.querySelectorAll("div.group.items-start")].pop();if(!g)return [];'
               'const m=[...document.querySelectorAll("button")].map(b=>b.getAttribute("aria-label")||"")'
               '.find(x=>x.startsWith("Select a model"))||"";'
               'const c=[...g.querySelectorAll("div.leading-relaxed")].pop()||g;'
               # Grok keeps "\n" inside <p> under white-space:normal; innerText would join the lines.
               'c.querySelectorAll("p,li").forEach(p=>p.style.whiteSpace="pre-wrap");'
               'return [[m.replace("Select a model","").trim()||"model",c.innerText.trim()]]})()',
}

SITES = [AISTUDIO, CHATGPT, GROK]


def find_or_open_tab(tunnel, site):
    for t in tunnel.http_json("/json/list"):
        if t.get("type") == "page" and site["tab"] in t.get("url", ""):
            return t
    # Tab is not open: open a blank one (Chromium 111+ requires PUT); run_site navigates it.
    return tunnel.http_json("/json/new", method="PUT")


class RateLimited(Exception):
    """AI Studio answered "reached your rate limit" for the current account."""


def account_order(cdp, tab, site):
    """AI Studio: accounts to try, starting with the one already selected in the tab (owner 2026-12-18:
    never switch the account except after a rate limit). [None] for sites without accounts."""
    accounts = site.get("accounts")
    if not accounts:
        return [None]
    if site["tab"] in tab.get("url", ""):
        current = cdp.js(site["account_js"])
        if not current:
            raise RuntimeError("cannot read the AI Studio account in the tab - prompt NOT sent")
        if current not in accounts:
            raise RuntimeError("AI Studio tab is on %s, not an allowed account - prompt NOT sent" % current)
    else:
        current = accounts[0]          # tab was not open at all: start with the first allowed account
    i = accounts.index(current)
    return accounts[i:] + accounts[:i]


def run_site(tunnel, site, prompt, timeout=TIMEOUT):
    """Returns a list of (label, result) where result = {"ok", "text", "err", "dt"}."""
    t0 = time.time()
    label = site["name"]
    cdp = None
    try:
        tab = find_or_open_tab(tunnel, site)
        cdp = CDP(tunnel, tab["webSocketDebuggerUrl"])
        # Background tabs are throttled by Chromium; report the tab as focused so streaming is not paused.
        cdp.call("Emulation.setFocusEmulationEnabled", enabled=True)
        limited = []
        for account in account_order(cdp, tab, site):
            try:
                rows = _attempt(cdp, site, prompt, timeout, account, t0)
            except RateLimited:
                limited.append(account)
                print("%s: rate limit on %s - switching to the next account" % (label, account), file=sys.stderr)
                continue
            if limited:
                rows = [(lb, dict(r, switched_from=limited)) for lb, r in rows]
            return rows
        raise RuntimeError("rate limit on all accounts: " + ", ".join(limited))
    except Exception as e:
        return [(label, {"ok": False, "err": "%s: %s" % (type(e).__name__, str(e)[:160]), "dt": time.time() - t0})]
    finally:
        if cdp:
            cdp.close()


def _attempt(cdp, site, prompt, timeout, account, t0):
    """One send + wait on one account (account None = site without accounts). Raises RateLimited."""
    ta = time.time()
    label = site["name"] + (" " + account if account else "")
    # Mark the old document, navigate, then wait for a NEW document (marker gone) that finished loading,
    # so input / guard / answers never run against the previous chat's DOM.
    cdp.js("window.__bp_old_doc = 1")
    nav = cdp.call("Page.navigate", url=site["new"].format(account=account) if account else site["new"])
    if nav.get("errorText"):
        raise RuntimeError("navigate: " + nav["errorText"])
    while not cdp.js('!window.__bp_old_doc && document.readyState === "complete" && !!(%s)' % site["input"]):
        if time.time() - ta > 40:
            raise RuntimeError("input field did not appear (logged out?)")
        time.sleep(1)
    time.sleep(1)
    if account:
        on = cdp.js(site["account_js"])
        if on != account:
            raise RuntimeError("AI Studio opened as %r, not %s - prompt NOT sent" % (on, account))
        if cdp.js(site["rate_limit_js"]):
            raise RateLimited(account)
    if site.get("level"):
        level = cdp.js("%s(%s)" % (site["level_js"], json.dumps(site["level"])))
        if level and level != site["level"]:
            raise RuntimeError("AI Studio thinking level is %r, not %s - prompt NOT sent" % (level, site["level"]))
    if site.get("setup"):
        if not cdp.js(site["setup"]):
            raise RuntimeError(site.get("setup_err", "chat setup failed") + " - prompt NOT sent")
        time.sleep(1)
    if not cdp.js(site["guard"]):
        raise RuntimeError(site["guard_err"])
    cdp.js('(()=>{const e=%s;e.focus();document.execCommand("selectAll");'
           'document.execCommand("delete");return true})()' % site["input"])
    cdp.call("Input.insertText", text=prompt)
    time.sleep(1)
    if site.get("ready") and not cdp.js(site["ready"]):
        raise RuntimeError("AI Studio settings changed before sending (URL context / thinking level) - prompt NOT sent")
    if site["send"] == "ENTER":
        cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter",
                 windowsVirtualKeyCode=13, text="\r")
        cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
    elif not cdp.js(site["send"]):
        raise RuntimeError("send button not found or disabled")
    last, stable = None, 0
    while True:
        time.sleep(POLL)
        if time.time() - ta > timeout:
            raise RuntimeError("timeout %ds" % timeout)
        if account and cdp.js(site["rate_limit_js"]):
            raise RateLimited(account)
        done = cdp.js(site["done"])
        if TRACE:
            with open(TRACE, "a") as tf:
                tf.write("%s %.0fs done=%s %s\n" % (label, time.time() - t0, done, cdp.js(
                    'JSON.stringify({url:location.href.slice(-50),turns:document.querySelectorAll(".chat-turn-container").length,'
                    'stop:[...document.querySelectorAll("button")].some(b=>/Stop/.test(b.innerText||"")),'
                    'tail:(([...document.querySelectorAll(".chat-turn-container")].pop()||{}).innerText||"").slice(-60)})')))
        if not done:
            stable = 0
            continue
        ans = cdp.js(site["answers"])
        # Empty answer = not finished yet (keep polling until timeout), unless the adapter says "done" is
        # reliable on its own (empty_ok: a finished model may return no visible text; it becomes a FAIL row).
        if not ans or (not site.get("empty_ok") and not all(text for _, text in ans)):
            stable, last = 0, None
            continue
        stable = stable + 1 if ans == last else 0
        last = ans
        if stable >= STABLE_POLLS:
            break
    dt = time.time() - t0
    return [("%s %s" % (label, m), {"ok": bool(text), "text": text, "err": "empty answer", "dt": dt})
            for m, text in last] or [(label, {"ok": False, "err": "no answer found", "dt": dt})]


def run(prompt, timeout=TIMEOUT):
    """All sites in parallel; any failure (VM down, tab closed, logged out) is a FAIL row, never an exception."""
    try:
        with Tunnel() as tunnel:
            ensure_browser(tunnel)
            with ThreadPoolExecutor(max_workers=len(SITES)) as pool:
                parts = list(pool.map(lambda s: run_site(tunnel, s, prompt, timeout), SITES))
    except Exception as e:
        return [("BROWSER", {"ok": False, "err": "%s: %s" % (type(e).__name__, str(e)[:160]), "dt": 0.0})]
    return [row for part in parts for row in part]


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or "Reply with exactly one line: PONG 42"
    for label, r in run(text):
        print("=" * 80)
        print("[%s] %.1fs" % (label, r["dt"]))
        print(r["text"] if r["ok"] else "FAIL: " + r["err"])
