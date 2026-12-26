#!/usr/bin/env python3
"""Scripted 5-bot panel for the local fallback path (box down).

Starts its own Chrome on a dedicated profile folder (PANEL_CHROME_PROFILE), so
the logins made once in that Chrome stay stored there. For each bot:

  1. open the site in a new tab on that Chrome (CDP port PANEL_CDP_PORT)
  2. paste the panel question with the three outlines inline (no file upload)
  3. send, wait until the answer stops growing, write OUTDIR/<bot>.md
  4. resume: a bot whose .md already holds an answer is skipped

OUTDIR/status.json is rewritten after every bot. Exit 0 when at least one bot
answered, 1 when none did, 2 when Chrome or the question files are missing.

Usage:
  python panel_local_bots.py --outdir DIR [--bots gemini,chatgpt,grok,muse,deepseek] [--only gemini]
                             [--prompt FILE] [--outlines FILE,FILE,FILE] [--timeout 420] [--force]
  python panel_local_bots.py --probe            (report which bots are signed in, ask nothing)
  python panel_local_bots.py --signin           (open the five sites for a one-time sign-in)
"""
import argparse
import asyncio
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote

import websockets

STATE_DIR = os.environ.get("PANEL_STATE_DIR") or r"C:\Users\<user>\AppData\Local\hermes\state"
RUN_DIR = os.path.join(STATE_DIR, "chatbot-run")
DEFAULT_PROMPT = os.path.join(RUN_DIR, "panel_prompt.txt")
CHROME = os.environ.get("PANEL_CHROME_EXE") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE = os.environ.get("PANEL_CHROME_PROFILE") or r"C:\Users\<user>\.hermes\chrome-panel"
ALL_BOTS = ["gemini", "chatgpt", "grok", "muse", "deepseek"]

SITES = {
    "gemini": {
        "url": "https://gemini.google.com/app",
        "input": ["rich-textarea div[contenteditable='true']", "div.ql-editor[contenteditable='true']", "div[contenteditable='true']", "textarea"],
        "send": ["button[aria-label*='Send' i]", "button[class*='send-button' i]", "button[type='submit']"],
    },
    "chatgpt": {
        "url": "https://chatgpt.com/",
        "input": ["div#prompt-textarea", "div[contenteditable='true']", "textarea#prompt-textarea"],
        "send": ["button[data-testid='send-button']", "button[aria-label*='Send' i]", "button[type='submit']"],
    },
    "grok": {
        "url": "https://grok.com/",
        "input": ["div[contenteditable='true']", "textarea", "input[type='text']"],
        "send": ["button[aria-label*='Send' i]", "button[type='submit']", "button[class*='send' i]"],
    },
    "muse": {
        "url": "https://muse.ai/",
        "input": ["div[contenteditable='true']", "textarea", "input[type='text']"],
        "send": ["button[aria-label*='Send' i]", "button[type='submit']", "button[class*='send' i]"],
    },
    "deepseek": {
        "url": "https://chat.deepseek.com/",
        "input": ["textarea", "div[contenteditable='true']"],
        "send": ["button[aria-label*='Send' i]", "button[type='submit']", "div[role='button'][class*='send' i]"],
    },
}

SIGNIN_URL_PARTS = ["accounts.google.com", "/auth/", "login", "signin", "sign-in"]
SIGNIN_TEXT = ["log in to get answers", "sign in to save activity", "sign up for free", "you need to sign in", "please sign in", "please log in"]
ANSWER_MIN_CHARS = 120
PROMPT_MIN_CHARS = 500
SEND_TIMEOUT = 25


class CDP:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0

    async def send(self, method, **params):
        self.i += 1
        mid = self.i
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            raw = await asyncio.wait_for(self.ws.recv(), timeout=30)
            msg = json.loads(raw)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(method + ": " + str(msg["error"])[:200])
                return msg.get("result", {})

    async def eval(self, expr):
        r = await self.send("Runtime.evaluate", expression=expr, returnByValue=True, userGesture=True)
        if r.get("exceptionDetails"):
            raise RuntimeError("js: " + str(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")

    async def enter_key(self):
        for kind in ("rawKeyDown", "keyUp"):
            await self.send("Input.dispatchKeyEvent", type=kind, key="Enter", code="Enter",
                            windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)


def http_json(port, path, method="GET"):
    req = Request(f"http://127.0.0.1:{port}{path}", method=method)
    with urlopen(req, timeout=15) as r:
        return json.loads(r.read())


def cdp_alive(port):
    try:
        http_json(port, "/json/version")
        return True
    except Exception:
        return False


def ensure_browser(port):
    """Return True when this call started Chrome (it is closed again at the end)."""
    if cdp_alive(port):
        return False
    if not os.path.exists(CHROME):
        raise SystemExit("chrome.exe not found: " + CHROME)
    os.makedirs(PROFILE, exist_ok=True)
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen([CHROME, f"--remote-debugging-port={port}", f"--user-data-dir={PROFILE}",
                     "--no-first-run", "--no-default-browser-check", "--window-size=1280,900", "about:blank"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=flags, close_fds=True)
    for _ in range(30):
        time.sleep(1)
        if cdp_alive(port):
            return True
    raise SystemExit("Chrome did not open the debug port " + str(port) + " on " + PROFILE)


async def open_tab(port, url):
    return await asyncio.to_thread(http_json, port, "/json/new?" + quote(url, safe=":/?&=%"), "PUT")


def find_input_js(sels):
    return "(() => { const sels = " + json.dumps(sels) + "; for (const s of sels) { const el = document.querySelector(s); if (el && (el.offsetParent || el.getClientRects().length)) return s; } return null; })()"


def set_text_js(sel, text):
    return ("(() => { const el = document.querySelector(" + json.dumps(sel) + "); if (!el) return 'no-el'; el.focus();"
            " if (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT') {"
            " const set = Object.getOwnPropertyDescriptor(el.constructor.prototype, 'value').set; set.call(el, " + json.dumps(text) + ");"
            " el.dispatchEvent(new Event('input', {bubbles: true}));"
            " } else { el.innerText = ''; document.execCommand('insertText', false, " + json.dumps(text) + "); } return 'ok'; })()")


def input_len_js(sel):
    return "(() => { const el = document.querySelector(" + json.dumps(sel) + "); return el ? ((el.innerText || el.value || '').trim().length) : -1; })()"


def click_send_js(sels):
    return "(() => { const sels = " + json.dumps(sels) + "; for (const s of sels) { const b = document.querySelector(s); if (b && !b.disabled && (b.offsetParent || b.getClientRects().length)) { b.click(); return s; } } return null; })()"


# Last "PICK ... outline" block on the page is the bot's answer (the pasted question sits above it).
PAGE_STATE_JS = r"""(() => {
  const t = ((document.body && document.body.innerText) || '');
  const re = /PICK[:\s\-]*(?:outline[\s\-]*)?(?:1|2|3|one|two|three)\b/ig;
  let m, idx = -1;
  while ((m = re.exec(t)) !== null) { idx = m.index; }
  const ans = idx >= 0 ? t.slice(idx, idx + 8000).trim() : null;
  return {n: t.length, ans: ans, href: location.href};
})()"""


def build_prompt(question, outline_paths):
    parts = [question.strip(), "", "The three candidate outlines follow in full.", ""]
    for p in outline_paths:
        name = Path(p).name
        num = "".join(ch for ch in name.split("-")[0] if ch.isdigit())[:1]
        parts.append(f"===== OUTLINE {num or '?'} ({name}) =====")
        parts.append(Path(p).read_text(encoding="utf-8", errors="replace").strip())
        parts.append("")
    parts.append("Answer using this exact shape and nothing before it. First line: the word PICK, a colon, a space, then outline1, outline2 or outline3, whichever is the best next article. Then a line starting WHY: giving your reasons. Then a line starting RUNNER-UP: naming the second best and why it lost. Judge each outline on how well it makes the site an authority on AI engineering and architecture, and on how likely it is to be found and cited by search and AI answers.")
    return "\n".join(parts)


def signed_out(state):
    href = (state.get("href") or "").lower()
    if any(p in href for p in SIGNIN_URL_PARTS):
        return True
    body = (state.get("low") or "")
    return any(m in body for m in SIGNIN_TEXT)


def write_status(outdir, done, bots, extra=None):
    st = {"stamp": Path(outdir).name, "mode": "local-scripted", "done": done,
          "updated": datetime.datetime.now().isoformat(timespec="seconds"), "bots": bots}
    if extra:
        st.update(extra)
    tmp = Path(outdir) / "status.json.tmp"
    tmp.write_text(json.dumps(st, indent=1), encoding="utf-8")
    os.replace(tmp, Path(outdir) / "status.json")


def write_report(outdir, folder, day, bots, report_path):
    answered = [b for b in ALL_BOTS if bots.get(b, {}).get("status") == "ok"]
    lines = ["ARTICLE OUTLINE PANEL REPORT " + day, "Mode: Windows local fallback (Instabox was down)",
             "Folder: " + folder, "Bots that answered: " + (", ".join(answered) or "none"),
             "Bots that did not: " + (", ".join(f"{b} ({bots[b].get('status')})" for b in ALL_BOTS if b not in answered) or "none"), ""]
    for b in ALL_BOTS:
        lines.append("=" * 20 + " " + b.upper() + " " + "=" * 20)
        if bots.get(b, {}).get("status") == "ok":
            lines.append((Path(outdir) / f"{b}.md").read_text(encoding="utf-8", errors="replace").strip())
        else:
            lines.append("NO ANSWER: " + str(bots.get(b, {}).get("reason") or bots.get(b, {}).get("status")))
        lines.append("")
    lines.append("=" * 20 + " WINDOWS HERMES SELECTION REPORT " + "=" * 20)
    try:
        lines.append(Path(report_path).read_text(encoding="utf-8", errors="replace").strip())
    except Exception as e:
        lines.append("selection report unreadable: " + str(e))
    out = Path(folder) / f"PANEL REPORT {day}.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(out)


async def load_bot(name, port, timeout=40):
    """Open the site and return (cdp, state). Never raises for a sign-in wall."""
    cfg = SITES[name]
    tab = await open_tab(port, cfg["url"])
    c = CDP(await websockets.connect(tab["webSocketDebuggerUrl"], max_size=None))
    await c.send("Page.enable")
    await c.send("Runtime.enable")
    deadline = time.time() + timeout
    state = None
    while time.time() < deadline:
        await asyncio.sleep(4)
        state = await c.eval(PAGE_STATE_JS)
        if state.get("href", "").startswith("http") and not any(p in state["href"].lower() for p in ["/accounts.", "/auth/login", "/sign-in", "signin"]):
            sel = await c.eval(find_input_js(cfg["input"]))
            if sel:
                return c, state, sel
    return c, state, None


async def bot_flow(name, port, outdir, prompt, timeout, force=False):
    cfg = SITES[name]
    out_md = Path(outdir) / f"{name}.md"
    if not force and out_md.exists() and not out_md.read_text(encoding="utf-8").startswith("SKIPPED"):
        return {"status": "ok", "resumed": True, "chars": out_md.stat().st_size}
    c = None
    try:
        c, state, sel = await load_bot(name, port)
        low = ((await c.eval("(document.body && document.body.innerText || '').slice(0,6000).toLowerCase()")) or "")
        state["low"] = low
        if not sel:
            if signed_out(state):
                return {"status": "needs-login", "reason": "site shows a sign-in page in the panel Chrome"}
            return {"status": "no-composer", "reason": "no chat box found on " + cfg["url"]}
        if signed_out(state):
            return {"status": "needs-login", "reason": "site asks for sign-in"}

        await c.eval(set_text_js(sel, prompt))
        got = -1
        for _ in range(12):
            await asyncio.sleep(1)
            got = await c.eval(input_len_js(sel))
            if got >= PROMPT_MIN_CHARS:
                break
        if got < PROMPT_MIN_CHARS:
            return {"status": "prompt-cut", "reason": f"chat box holds {got} of {len(prompt)} characters"}

        clicked = await c.eval(click_send_js(cfg["send"]))
        sent = False
        for _ in range(10):
            await asyncio.sleep(1)
            if await c.eval(input_len_js(sel)) < 200:
                sent = True
                break
        if not sent:
            await c.eval("(() => { const el = document.querySelector(" + json.dumps(sel) + "); if (el) el.focus(); })()")
            await c.enter_key()
            for _ in range(8):
                await asyncio.sleep(1)
                if await c.eval(input_len_js(sel)) < 200:
                    sent = True
                    break
        if not sent:
            return {"status": "send-failed", "reason": "question stayed in the chat box after Send and Enter"}

        deadline = time.time() + timeout
        prev_n, prev_ans = -1, None
        while time.time() < deadline:
            await asyncio.sleep(5)
            s = await c.eval(PAGE_STATE_JS)
            ans = s.get("ans")
            if ans and len(ans) >= ANSWER_MIN_CHARS and ans == prev_ans and abs(s.get("n", 0) - prev_n) <= 40:
                out_md.write_text(ans.strip() + "\n", encoding="utf-8")
                return {"status": "ok", "chars": len(ans), "url": s.get("href")}
            prev_n, prev_ans = s.get("n", 0), ans
        return {"status": "timeout", "reason": "no finished answer within " + str(timeout) + " seconds"}
    except Exception as e:
        return {"status": "error", "reason": str(e)[:300]}
    finally:
        if c is not None:
            try:
                await c.send("Page.close")
            except Exception:
                pass
            try:
                await c.ws.close()
            except Exception:
                pass


async def probe(port):
    out = {}
    for name in ALL_BOTS:
        c = None
        try:
            c, state, sel = await load_bot(name, port, timeout=30)
            state["low"] = (await c.eval("(document.body && document.body.innerText || '').slice(0,6000).toLowerCase()")) or ""
            out[name] = "signed-in" if sel and not signed_out(state) else ("needs-login" if signed_out(state) else "no-chat-box")
            out[name + "_url"] = state.get("href")
        except Exception as e:
            out[name] = "error: " + str(e)[:150]
        finally:
            if c is not None:
                try:
                    await c.send("Page.close")
                except Exception:
                    pass
                try:
                    await c.ws.close()
                except Exception:
                    pass
    print(json.dumps(out, indent=1))


async def signin(port):
    for name in ALL_BOTS:
        await open_tab(port, SITES[name]["url"])
    print("SIGNIN_TABS_OPEN: sign in to each of the five sites in this Chrome window, then close it")


async def main_async(args):
    started = await asyncio.to_thread(ensure_browser, args.port)
    print("chrome:", http_json(args.port, "/json/version").get("Browser"), "profile:", PROFILE, "started_by_script:", started, flush=True)
    try:
        if args.probe:
            await probe(args.port)
            return 0
        if args.signin:
            await signin(args.port)
            return 0
        question = Path(args.prompt).read_text(encoding="utf-8")
        outlines = [x for x in args.outlines.split(",") if x]
        prompt = build_prompt(question, outlines)
        print("prompt chars:", len(prompt), flush=True)
        bots = [b.strip() for b in args.bots.split(",") if b.strip()]
        if args.only:
            bots = [args.only]
        bad = [b for b in bots if b not in SITES]
        if bad:
            raise SystemExit("unknown bot: " + ",".join(bad))
        results = {}
        write_status(args.outdir, False, {b: {"status": "running"} for b in bots}, {"prompt_chars": len(prompt)})

        async def one(b):
            r = await bot_flow(b, args.port, args.outdir, prompt, args.timeout, args.force)
            r.pop("resumed", None)
            print(b + ":", json.dumps(r), flush=True)
            return b, r

        for fut in asyncio.as_completed([asyncio.create_task(one(b)) for b in bots]):
            b, r = await fut
            results[b] = r
            write_status(args.outdir, False, {**{x: {"status": "running"} for x in bots if x not in results}, **results},
                         {"prompt_chars": len(prompt)})
        ok = [b for b, r in results.items() if r.get("status") == "ok"]
        write_status(args.outdir, True, results, {"prompt_chars": len(prompt), "ok": ok})
        return 0 if ok else 1
    finally:
        if started:
            try:
                b = CDP(await websockets.connect(http_json(args.port, "/json/version")["webSocketDebuggerUrl"], max_size=None))
                await b.send("Browser.close")
            except Exception:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="")
    ap.add_argument("--bots", default=",".join(ALL_BOTS))
    ap.add_argument("--only", default="")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--outlines", default="")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PANEL_CDP_PORT", "9333")))
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--signin", action="store_true")
    args = ap.parse_args()
    if not args.probe and not args.signin:
        if not args.outdir:
            raise SystemExit("--outdir required")
        os.makedirs(args.outdir, exist_ok=True)
        if not args.outlines:
            today = datetime.date.today().isoformat()
            state = Path(STATE_DIR) / f"panel_{today}.json"
            if state.exists():
                args.outlines = ",".join(json.loads(state.read_text(encoding="utf-8")).get("outlines", []))
        if not args.outlines:
            raise SystemExit("--outlines required")
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    sys.exit(main())
