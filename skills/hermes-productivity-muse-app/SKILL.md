---
name: muse-app
description: Use when Vinny asks to open the Muse app on Windows.
version: 1.0.0
author: Fifi
license: MIT
metadata:
  hermes:
    tags: [windows, app, launcher, muse]
    related_skills: []
---

## When to Use

Vinny says "turn on Muse", "open the Muse app", "launch Muse" or similar
Windows app-launch requests naming Muse.

# Muse app launcher

Muse is a Windows Store app on Vinny's machine: `Facebook.Muse_8xx8rvfyw5nnt`.
No useful Start Menu grep hit, no `muse.exe` in PATH. Launch it by
AppUserModelID through explorer.

## Launch

```bash
explorer.exe "shell:AppsFolder\\Facebook.Muse_8xx8rvfyw5nnt!App"
```

Re-resolve the AppUserModelID if that ever fails:

```bash
powershell.exe -NoProfile -Command "Get-StartApps | Where-Object { \$_.Name -like '*Muse*' } | Select-Object Name, AppID | Format-List"
```

Expected: `AppID : Facebook.Muse_8xx8rvfyw5nnt!App`.

## Verify it actually opened

`explorer.exe` exits non-zero even on success, so its exit code means nothing.
Wait ~5 seconds, then check for the real process:

```bash
tasklist | grep -i muse
```

Expected: `Muse.Root.exe` with a PID (e.g. `Muse.Root.exe  32276  Console`).
Report that line as the confirmation. If absent, re-resolve the AppUserModelID
with the Get-StartApps command and retry once before reporting failure.

## Pitfalls

- Process name is `Muse.Root`, not `Muse`; `grep -i muse` still matches it.
- The app runs inside `ApplicationFrameHost.exe`; that host alone is NOT proof
  Muse opened, it hosts any UWP app.
- Do not grep Start Menu folders for it: returned nothing when checked.