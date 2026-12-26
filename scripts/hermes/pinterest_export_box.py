#!/usr/bin/env python3
"""Pull the Pinterest analytics overview CSV inside InstaBox from signed-in Chromium over CDP."""
import glob, os, sys, time

PORT = sys.argv[1] if len(sys.argv) > 1 else "9223"
STAGE = sys.argv[2] if len(sys.argv) > 2 else "/data/home/pin-dl"
URL = ("https://analytics.pinterest.com/overview/?age=all&aggregation=last30d"
       "&content_type=all&source_type=all&selected_split=NO_SPLIT"
       "&include_realtime=true&include_curated=created&pin_format=all"
       "&device_type=all&gender=all")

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
        browser = p.chromium.connect_over_cdp("http://127.0.0.1:%s" % PORT)
        ctx = browser.contexts[0]
        page = None
        for pg in ctx.pages:
            if "analytics.pinterest.com" in pg.url:
                page = pg
                break
        if page is None:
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
            except Exception as exc:
                state = "EVAL_RETRY: %s" % exc
            if state == "CLICKED":
                break
            blank = False
            try:
                blank = len(page.evaluate("document.body ? document.body.innerText.trim() : ''")) < 40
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

        print("CSV: %s" % csv)
        return 0


if __name__ == "__main__":
    sys.exit(main())
