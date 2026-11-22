---
name: browser-automation
description: "Use Playwright with real Chrome to render JS websites."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Web, Browser, Playwright, Chrome]
    related_skills: [scrapling, blocked-page-recovery, rotunda-browser]
---

# Browser automation with real Chrome on this machine

This box has Google Chrome installed at `/usr/bin/google-chrome-stable` and `DISPLAY=:1` set for headed mode. Playwright 1.64.1 is installed system-wide. Use this skill when a site needs a real browser (JS rendering, login walls, bot checks) and plain HTTP fetchers won't render it.

## Environment facts (read-only, do not restate as procedure)

| thing | value |
|---|---|
| Chrome binary | `/usr/bin/google-chrome-stable` |
| Playwright | 1.64.1 (system-wide, NOT in the execute_code kernel) |
| Display | `DISPLAY=:1` |
| Python for browser scripts | `python3` from terminal, system interpreter |

## Procedure

1. **Verify Chrome is present.** `which google-chrome-stable`, must return `/usr/bin/google-chrome-stable`.
2. **Write the Playwright script** to a scratch file (e.g. `/tmp/browser_job.py`). Use the **sync** API (`sync_playwright`), never async with Playwright.
3. **Launch with the real Chrome binary**, not Chromium:
   ```python
   browser = p.chromium.launch(
       executable_path="/usr/bin/google-chrome-stable",
       headless=False,
       args=["--no-sandbox", "--disable-dev-shm-usage"]
   )
   ```
4. **Navigate and wait for JS hydration.** `page.goto(url, wait_until="networkidle", timeout=60000)` then `page.wait_for_timeout(8000)` or longer for heavy pages.
5. **Extract data.** `page.title()`, `page.inner_text("body")`, `page.screenshot(path=...)`.
6. **Close the browser.** `browser.close()`.
7. **Run via terminal**, never execute_code:
   ```bash
   python3 /tmp/browser_job.py
   ```

## Pitfalls

- **Playwright is not importable inside execute_code.** That kernel lacks the `playwright` module. Always write the script to a file and run it with `terminal()`. A `ModuleNotFoundError` means you ran in the wrong kernel.
- **Do not use async/await with Playwright.** The `browser_exec` tool's pre-imported helpers (`new_tab`, `wait_for_load`, `page_info`, `js`, `capture_screenshot`) are synchronous. `await` outside an async function raises `SyntaxError`.
- **Use `--no-sandbox`.** Chrome refuses to launch as root in a container without it.
- **Prefer the real Chrome binary over Chromium.** Some sites fingerprint-block Chromium but pass Chrome. The user corrected this explicitly: `google-chrome-stable`, not `chromium`.
- **Headed mode renders visibly on DISPLAY=:1.** If the user needs to see the browser, keep `headless=False`. If they don't, `headless=True` still works but the display is unused.
- **JS-heavy sites may not hydrate instantly.** `networkidle` alone can return before trend graphs paint. Add `page.wait_for_timeout(5000-10000)` after navigation and re-extract if the body comes back empty.

## When to use this vs alternatives

| Situation | Use |
|---|---|
| Plain HTML page, no JS | `scrapling` `Fetcher` (tier 1), cheaper, faster |
| JS-heavy or blocked page | This skill: real Chrome via Playwright |
| Fingerprint bot-wall | `rotunda-browser` (Firefox with real fingerprint) |
| 403/429/paywall/WAF | `blocked-page-recovery` ladder, try archives before a live browser |

## Smoke test

```bash
cd /tmp && cat > browser_smoke.py << 'EOF'
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/usr/bin/google-chrome-stable",
        headless=False,
        args=["--no-sandbox", "--disable-dev-shm-usage"]
    )
    page = browser.new_page()
    page.goto("https://example.com", wait_until="networkidle", timeout=30000)
    print(page.title())
    print(page.inner_text("body")[:200])
    browser.close()
EOF
python3 browser_smoke.py
# expect: prints 'Example Domain' and the body text
```
