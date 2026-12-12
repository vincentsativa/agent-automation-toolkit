#!/usr/bin/env python3
"""Pull the Pinterest analytics overview CSV from the signed-in Chrome via CDP.

The analytics SPA can paint its header before the body and hold that blank state
for a minute or more, so the Export button is polled for instead of assumed:
30s blank-body reload, then poll to 150s. Writes the CSV into every Downloads
directory pinterest_performance.py scans, prints its path.
"""
import glob, os, shutil, subprocess, sys, time

# The agent shell resolves `python3` to a venv without playwright. Re-exec once
# under an interpreter that can import it, so the documented command just works.
def _ensure_playwright():
    try:
        import playwright  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("PIN_EXPORT_REEXEC"):
        sys.exit("NO_PLAYWRIGHT_INTERPRETER")
    for cand in (os.path.expanduser("~/.hermes/venv/bin/python3"),
                 "/usr/bin/python3", "/usr/local/bin/python3"):
        if not os.path.exists(cand):
            continue
        if subprocess.run([cand, "-c", "import playwright"],
                          capture_output=True).returncode == 0:
            env = dict(os.environ, PIN_EXPORT_REEXEC="1")
            os.execve(cand, [cand, os.path.abspath(__file__)] + sys.argv[1:], env)
    sys.exit("NO_PLAYWRIGHT_INTERPRETER")


_ensure_playwright()

URL = ("https://analytics.pinterest.com/overview/?age=all&aggregation=last30d"
       "&content_type=all&source_type=all&selected_split=NO_SPLIT"
       "&include_realtime=true&include_curated=created&pin_format=all"
       "&device_type=all&gender=all")
DL_DIRS = [".../<user>/Downloads", os.path.expanduser("~/Downloads")]
STAGE = "~/.hermes/cache/scratch/pin-dl"

EXPORT_JS = """() => {
  const b = [...document.querySelectorAll("button")]
    .filter(e => /^Export/.test((e.innerText || "").trim()));
  if (!b.length) return "NO_EXPORT_BUTTON";
  b[0].click();
  return "CLICKED";
}"""


def main():
    from playwright.sync_api import sync_playwright

    os.makedirs(STAGE, exist_ok=True)
    for f in glob.glob(STAGE + "/*"):
        try:
            os.remove(f)
        except OSError:
            pass

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        ctx = browser.contexts[0]
        page = None
        for pg in ctx.pages:
            if "analytics.pinterest.com" in pg.url:
                page = pg
                break
        created = page is None
        if created:
            page = ctx.new_page()
        page.bring_to_front()
        cdp = ctx.new_cdp_session(page)
        cdp.send("Browser.setDownloadBehavior",
                 {"behavior": "allow", "downloadPath": STAGE, "eventsEnabled": True})

        state = "NO_EXPORT_BUTTON"
        reloaded = False
        deadline = time.time() + 150
        while time.time() < deadline:
            try:
                if not page.url.startswith("https://analytics.pinterest.com"):
                    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
                state = page.evaluate(EXPORT_JS)
            except Exception as exc:  # navigation mid-poll
                state = "EVAL_RETRY: %s" % exc
            if state == "CLICKED":
                break
            blank = False
            try:
                blank = len(page.evaluate("document.body ? document.body.innerText.trim() : \"\"")) < 40
            except Exception:
                pass
            if blank and not reloaded and time.time() > deadline - 120:
                reloaded = True
                try:
                    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
                except Exception:
                    pass
            time.sleep(2)

        if state != "CLICKED":
            print("EXPORT_CLICK_FAILED state=%s url=%s" % (state, page.url))
            return 1

        csv = None
        end = time.time() + 120
        while time.time() < end and not csv:
            hits = [f for f in glob.glob(STAGE + "/*")
                    if os.path.getsize(f) > 0 and not f.endswith(".crdownload")]
            if hits:
                csv = max(hits, key=os.path.getmtime)
                break
            time.sleep(2)

        if not csv:
            print("DOWNLOAD_FAILED clicked but no file in %s" % STAGE)
            return 1

        for d in DL_DIRS:
            os.makedirs(d, exist_ok=True)
            shutil.copy2(csv, os.path.join(d, os.path.basename(csv)))
        print("CSV: %s" % csv)
        print("COPIED: %s" % ", ".join(DL_DIRS))
        return 0


if __name__ == "__main__":
    sys.exit(main())
