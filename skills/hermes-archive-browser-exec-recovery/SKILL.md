---
name: browser-exec-recovery
description: Use when browser_exec fails with BU_CDP_URL unreachable.
trigger: "browser_exec fails with 'BU_CDP_URL ... unreachable' or 'actively refused it', or the browser harness cannot connect to the automation Chrome."
---

# Browser Exec Backend Recovery

When `browser_exec` fails with a fatal error like:

```
browser-harness: fatal: BU_CDP_URL=http://127.0.0.1:9223 unreachable after 30s:
<urlopen error [WinError 10061] ... actively refused it> -- is the dedicated
automation Chrome running?
```

The dedicated automation Chrome is not running. The harness needs a Chrome
instance listening on the CDP port. Recover by launching it manually, then
retry the `browser_exec` call.

## Recovery steps

1. Launch the dedicated Chrome in the background with the remote-debugging
   port and its dedicated user-data-dir. Use `terminal(background=true)` -
   do NOT use `&` in a foreground command (the terminal tool rejects it).

   On this Windows host the dedicated profile lives at
   `$LOCALAPPDATA/hermes/chrome-kw`:

   ```bash
   "/c/Program Files/Google/Chrome/Application/chrome.exe" \
     --remote-debugging-port=9223 \
     --user-data-dir="$LOCALAPPDATA/hermes/chrome-kw" \
     --no-first-run --no-default-browser-check about:blank
   ```

2. Verify the CDP endpoint is up before retrying:

   ```bash
   sleep 5; curl -s http://127.0.0.1:9223/json/version
   ```

   A JSON response with `webSocketDebuggerUrl` confirms readiness.

3. Retry the `browser_exec` call. The harness connects to the already-running
   Chrome. Use a named session (`session='...'`) to keep the work isolated.

## Notes

- The dedicated user-data-dir (`chrome-kw` here) is a persistent Chrome
  profile that already exists on the host, reuse it rather than creating a
  fresh one, so cookies/session state carry over.
- This is a positive fix, not a "browser is broken" claim. The browser
  backend works once the automation Chrome is up.
- For Google Trends specifically, the manual-Chrome path is more reliable
  than scraping via Firecrawl (which returns HTTP 429 from Trends).
