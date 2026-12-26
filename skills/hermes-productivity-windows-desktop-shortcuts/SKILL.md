---
name: windows-desktop-shortcuts
description: Use when Vinny asks to open a desktop shortcut or web app.
version: 1.0.0
author: Fifi
license: MIT
metadata:
  hermes:
    tags: [windows, launcher, shortcut, browser, app]
    related_skills: [muse-app]
---

## When to Use

Vinny names a desktop shortcut or app and says "open it", "click it", "can you access it", or asks to act inside a site/app he keeps on the Desktop (X, LinkedIn, dev.to, Pinterest).

## Read the shortcut first

Desktop shortcuts live in `C:/Users/<user>/OneDrive/Desktop/*.lnk`. Confirm it exists and see what it really points at:

```bash
ls -la "C:/Users/<user>/OneDrive/Desktop/X.lnk"
file "C:/Users/<user>/OneDrive/Desktop/X.lnk"
```

`file` prints the target exe, working dir and any Profile/app arguments. Chrome shortcuts are normally `chrome_proxy.exe` pointing at a `Web Applications\_crx_<id>` web-app profile.

## Launch it

```bash
cmd.exe /c start "" "C:\Users\<user>\OneDrive\Desktop\X.lnk"
```

Wait ~4 to 5 seconds.

## Verify and read the screen

Do not rely on the exit code. List windows, find the new one by title, then capture its window id:

- `computer_use action=list_windows` -> `chrome.exe` pid + `window_id` + title (e.g. "X", "Linkdin PhantomByte").
- `computer_use action=capture mode=vision pid=<pid> window_id=<window_id>` -> returns the vision read of what is on screen.

Report the read (feed, tabs, badges) briefly; do not dump the whole screenshot.

## Taking actions inside the page (browser_exec vs computer_use)

- A shortcut-launched Chrome web app runs in its OWN Chrome profile. `browser_exec` on a fresh session does not share that profile and comes in logged out.
- To act with clicks/typing on the logged-in page: drive the shortcut window with `computer_use` (click by vision/coords).
- Do not promise `browser_exec(local=true)` gets you in. In practice its Chrome instance is still a separate one with fresh cookies, so a site he is logged into on the shortcut shows logged out there (seen with Pinterest). Treat the shortcut window via `computer_use` as the login-carrying path; local mode only avoids the shortcut's profile, not the session wall.
- When a site refuses `browser_exec` outright (e.g. HTTP 403 on x.com), that is a server-side block on the tool's requests, unrelated to login state. Report it as blocked and fall back to the shortcut window, do not keep retrying local mode.

## The remote-debugging port (how browser_exec reaches a logged-in Chrome)

`browser_exec` drives the Chrome at `browser.cdp_url` in `C:\Users\<user>\AppData\Local\hermes\config.yaml` (line 79, `http://127.0.0.1:9223`), a headless instance on its own profile (`C:\Users\<user>\.hermes\chrome-debug-9223`). Two independent things must be true to reach a real, logged-in Chrome:

1. Chrome runs with `--remote-debugging-port=9222` AND a non-default `--user-data-dir`. Chrome 136+ (checked on 159) silently ignores the port flag on the default user data dir: the flag on a Default-profile shortcut opens no port at all. The flag alone is not enough; the non-default dir is the fix.
2. `browser.cdp_url` points at that port (9222). Editing config.yaml is a config change -> approval block.

Debug profile setup (already done once, repeat if the dir is lost):
- Close Chrome, then copy his User Data to a non-default dir, caches excluded (~1.1 GB):
  ```
  robocopy "C:\Users\<user>\AppData\Local\Google\Chrome\User Data" "C:\Users\<user>\.hermes\chrome-debug-profile" /E /XD "Cache" "Code Cache" "Service Worker" "GPUCache" "GPUPersistentCache" "GrShaderCache" "GraphiteDawnCache" "ShaderCache" "component_crx_cache" "extensions_crx_cache" "optimization_guide_model_store" "Crashpad" "BrowserMetrics" /R:1 /W:1
  ```
- Append to the four web-app shortcuts (X, Pinterest, DEV.TO PHANTOMBYTE, Linkdin PhantomByte):
  `--remote-debugging-port=9222 --user-data-dir="C:\Users\<user>\.hermes\chrome-debug-profile"`
  The web apps still open (app-id and Web Applications carry over), so Muse or anything else clicking the shortcuts keeps working. Say this when asked about side effects.
- Cookies do NOT survive the copy: Chrome keeps ~48 of 298 and zero for x.com/pinterest.com/linkedin.com/dev.to (verified via CDP `Network.getAllCookies`). The clone comes up logged out; each app needs a one-time login in the clone window. Never promise the copy carries logins.
- Verify: `curl -s http://127.0.0.1:9222/json/version` (empty = closed). Read a page's text with a small node script over the CDP WebSocket (node 26 has global `WebSocket`), or `browser_exec` once cdp_url points at 9222.
- Do NOT edit `Google Chrome.lnk` unless he asks: his normal Chrome is usually running, the flag does nothing until it is closed and relaunched (costs his tabs), and the debug port belongs on the web-app shortcuts, not his main browser.
- If attaching to his real Chrome is the goal, confirm closing/relaunching Chrome is acceptable; it kills his open tabs.

## Pitfalls

- Do NOT experiment on the live default Chrome profile: never launch Chrome headless against `C:\Users\<user>\AppData\Local\Google\Chrome\User Data`, never point a probe or test at it, and never force-kill Default-profile Chrome unless he asked. `--headless=new` on the real profile plus a `taskkill /F` left a stale `lockfile` / `Default\LOCK` behind; the next launch saw the profile as in use and exited, so Chrome, X and every other app would not open until I deleted those files. Any test goes in a scratch `--user-data-dir`, or not at all.
- Before any change to his shortcuts, apps or profile: state the rollback in one line, then change and verify in the same turn. After a session of touching his stuff, re-verify every touched shortcut's args and that his apps still launch and are logged in; a broken app after a change is my fault, not a Chrome quirk.
- If an app stops opening after Chrome work, first look for stale `lockfile` / `Default\LOCK` in the User Data dir, then check nothing is already running on that profile (launching a second Chrome on a busy profile exits silently and opens nothing).
- When he says "make it an MCP", the deliverable is the MCP server, not a debugging excursion: build it in a scratch directory, use the real profile read-only (or his already-running window via computer_use) and never restructure his shortcuts or profile to enable it.
- Shortcut names are often misspelled ("Linkdin PhantomByte.lnk"). Grep the Desktop listing case-insensitively for the site name rather than exact match.
- Never assert what a mode does from memory: when asked whether browser use or computer use can reach a site, test it and quote the result. Claiming `local=true` drives his real Chrome profile was wrong and had to be retracted twice.
- When he says "open my real Chrome", open HIS Chrome (the default profile / `Google Chrome.lnk`), not the site's shortcut window.
- Verify a shortcut's real target/args with PowerShell `WScript.Shell.CreateShortcut(path)` (TargetPath, Arguments, IconLocation); `file` on the .lnk also shows Target but not args as cleanly. If a shortcut path has a space in it, quote the whole path when passing to CreateShortcut in a script (a shell-quoted `$f` in a one-liner breaks on the space and errors "must end with .lnk or .url").
- Do not claim `browser_exec(local=true)` drives his real Chrome profile. It does not: it is a separate headless instance on its own profile, logged out of anything he is signed into. I said this wrong once and had to correct it; the debug-port route above is the only way to attach to the real profile.
- `taskkill /IM chrome.exe` (or `/F`) also kills the Hermes headless Chrome on port 9223; `browser_exec` then fails with `BU_CDP_URL=http://127.0.0.1:9223 unreachable ... dedicated automation Chrome running` until it relaunches. Kill only the Default-profile Chrome (`--user-data-dir=` not `chrome-debug-9223`) when clearing the way for the shortcut launch.
- `cmd.exe /c start` always returns 0 even if the window never appears; always confirm with `list_windows`.
- `computer_use` needs the window id from `list_windows`; the title alone is not enough.
- `computer_use` is far more token-heavy than `browser_exec` (every step sends a full screenshot to the vision model, thousands of tokens per call). Use `browser_exec` for anything that does not need a logged-in profile; reserve `computer_use` for login-walled or tool-blocked sites.
