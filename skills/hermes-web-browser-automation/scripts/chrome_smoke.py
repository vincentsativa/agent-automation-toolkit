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
