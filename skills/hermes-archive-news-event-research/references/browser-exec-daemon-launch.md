# browser_exec daemon launch fix (Windows)

## Symptom
`browser_exec` fails immediately with:
```
browser-harness: fatal: BU_CDP_URL=http://127.0.0.1:9223 unreachable after 30s:
<urlopen error [WinError 10061] No connection could be made because the target
machine actively refused it> -- is the dedicated automation Chrome running?
```
This means the automation Chrome daemon is NOT running. It is a setup state,
not a "browser is broken" condition. The fix is to launch it, then retry.

## Fix: launch the automation Chrome manually
Start it as a long-lived background process (no notify_on_complete, it is a
daemon that never exits):

```bash
# background=true, silent (daemon)
"/c/Program Files/Google/Chrome/Application/chrome.exe" --remote-debugging-port=9223 \
  --user-data-dir="$LOCALAPPDATA/Temp/hermes-chrome-kw" \
  --no-first-run --no-default-browser-check about:blank
```

Then verify the daemon is up before running any browser_exec batch:
```bash
curl -s http://127.0.0.1:9223/json/version | head -c 300
```
A JSON response with `"Browser": "Chrome/..."` confirms it is ready.

## Rules
- Use a DEDICATED `--user-data-dir` (e.g. `$LOCALAPPDATA/Temp/hermes-chrome-kw`),
  never the user's default Chrome profile.
- Pass `session='<name>'` to every `browser_exec` call so the harness reuses the
  same daemon (avoids triggering local remote-debugging prompts / chrome://inspect).
- Chrome path on this host: `/c/Program Files/Google/Chrome/Application/chrome.exe`.
- Do NOT use `&` backgrounding in a foreground terminal call, the terminal tool
  rejects it. Use `background=true` instead.

## Proven
Verified working August 18, 2026 during Google Trends keyword research. After
launching the daemon, all three Trends batches loaded and extracted cleanly.
