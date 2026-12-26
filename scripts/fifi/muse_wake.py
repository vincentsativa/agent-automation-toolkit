"""META APP WAKE - Fifi's cron script for the Muse desktop app.

Wakes the Muse app so it comes back online:
  1. launches it when it is not running
  2. restores its window when minimized and brings it to the foreground
  3. nudges the mouse 1px so Windows idle resets and the app's presence gate
     reports "engaged" (that is what wakes its cloud VM instead of parking it)

Prints nothing on success so a cron run stays quiet. Prints one line and exits
non-zero when the app could not be brought to the front or never reported
engaged, so the cron delivery shows the failure.

    python muse_wake.py            wake it, silent on success
    python muse_wake.py --verbose  also print what happened
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

APP_ID = r"Facebook.Muse_8xx8rvfyw5nnt!App"
EXE = "Muse.Root.exe"
LOG_PATH = (
    Path(os.environ.get("LOCALAPPDATA", r"C:\Users\<user>\AppData\Local"))
    / "Packages"
    / "Facebook.Muse_8xx8rvfyw5nnt"
    / "LocalState"
    / "logs"
    / "debug.jsonl"
)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
SW_RESTORE = 9
SW_SHOW = 5
VK_MENU = 0x12


def verbose_print(msg, verbose):
    if verbose:
        print(msg, flush=True)


def muse_pids():
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {EXE}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
    except Exception:
        return set()
    pids = set()
    for line in out.splitlines():
        parts = [p.strip().strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[0].lower() == EXE.lower():
            try:
                pids.add(int(parts[1]))
            except ValueError:
                pass
    return pids


def find_window(pids):
    """The app's main Muse window: the largest titled top-level window owned by
    Muse.Root.exe (the small ambient pill is also titled Muse, so skip it)."""
    found = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(hwnd, _lparam):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and user32.GetWindowTextLengthW(hwnd) > 0:
            ex_style = user32.GetWindowLongW(hwnd, -20)
            if ex_style & 0x80:  # WS_EX_TOOLWINDOW: the ambient pill, not the app window
                return True
            buf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, buf, 256)
            if buf.value == "Muse":
                rect = wt.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                area = max(0, rect.right - rect.left) * max(0, rect.bottom - rect.top)
                found.append((area, hwnd))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    if not found:
        return None
    found.sort(reverse=True)
    return found[0][1]


def launch_app():
    subprocess.Popen(
        ["explorer.exe", rf"shell:AppsFolder\{APP_ID}"],
        close_fds=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def bring_to_front(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    else:
        user32.ShowWindow(hwnd, SW_SHOW)
    user32.ShowWindow(hwnd, SW_SHOW)
    if user32.GetForegroundWindow() != hwnd:
        fg = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        cur_tid = kernel32.GetCurrentThreadId()
        if fg_tid:
            user32.AttachThreadInput(cur_tid, fg_tid, True)
        # ALT tap lets this background process take the foreground lock.
        user32.keybd_event(VK_MENU, 0, 0, 0)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.keybd_event(VK_MENU, 0, 2, 0)
        if fg_tid:
            user32.AttachThreadInput(cur_tid, fg_tid, False)
    time.sleep(0.3)
    return user32.GetForegroundWindow() == hwnd


def nudge_input():
    # relative 1px move and back: counts as input, moves nothing the user sees.
    user32.mouse_event(0x0001, 1, 0, 0, 0)
    time.sleep(0.05)
    user32.mouse_event(0x0001, -1, 0, 0, 0)


def presence_engaged_since(start_epoch):
    """True when the app log shows a Presence 'active ... reason=engaged' line
    written at or after start_epoch."""
    try:
        text = LOG_PATH.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    for line in reversed(text.splitlines()[-80:]):
        if "[Presence]" not in line or "reason=engaged" not in line:
            continue
        try:
            obj = json.loads(line)
            ts = datetime.fromisoformat(obj["ts"].replace("Z", "+00:00"))
        except Exception:
            continue
        return ts.astimezone(timezone.utc).timestamp() >= start_epoch - 1
    return False


def main():
    verbose = "--verbose" in sys.argv[1:]
    started = time.time()
    pids = muse_pids()
    launched = False
    if not pids:
        verbose_print("Muse not running; launching it", verbose)
        launch_app()
        launched = True

    deadline = time.time() + 35
    hwnd = None
    while time.time() < deadline:
        pids = muse_pids()
        if pids:
            hwnd = find_window(pids)
            if hwnd:
                break
        if not launched and time.time() - started > 5:
            break
        time.sleep(0.5)
    if not hwnd:
        print("Meta App wake: no Muse window found (app did not start or is still loading).")
        return 1

    ok = bring_to_front(hwnd)
    nudge_input()
    time.sleep(0.5)
    if not ok:
        # one more try after input, in case the foreground lock was the blocker
        ok = bring_to_front(hwnd)
        nudge_input()
    verbose_print(f"Muse window {hwnd} in front: {ok}", verbose)
    if not ok:
        print("Meta App wake: Muse window could not be brought to the foreground.")
        return 1

    engaged = False
    end = time.time() + 12
    while time.time() < end:
        if presence_engaged_since(started):
            engaged = True
            break
        time.sleep(0.5)
    verbose_print(f"Muse reports engaged: {engaged}", verbose)
    if not engaged and not launched:
        # Window was already in front/active; engagement line may be older than this run.
        verbose_print("No fresh engaged line (app may already have been active).", verbose)
        return 0
    if not engaged:
        print("Meta App wake: Muse did not report engaged after launch.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
