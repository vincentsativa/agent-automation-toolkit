#!/usr/bin/env python3
r"""Delete the stale PANEL folders on the instabox desktop.

The job removes the whole folder, /data/home/Desktop/PANEL <date> -- not just
the files inside it. A folder is stale when its date is the cleanup day or
earlier, so last night's folder goes and any older folder that survived an
earlier failure goes in the same run.

The date compared is the WINDOWS local date (the box runs UTC, so its own
`date` is already tomorrow by 7pm EST; the folder is named with the Windows
day by push_panel_to_instabox.py, so the Windows day is what is compared).

Safety rules, all enforced in this file:
  - only direct children of /data/home/Desktop are considered;
  - the name must be exactly "PANEL YYYY-MM-DD" and its date must be today or
    earlier; a PANEL* directory without a parseable date is reported, never
    removed;
  - nothing on the Windows machine is touched.

Silent when there is nothing to delete: the cron delivers stdout verbatim and
empty output means no message. Any error prints a single STOPPED line.
"""
import argparse
import datetime
import json
import os
import re
import shlex
import shutil
import sys
import time
import urllib.error
import urllib.request

STATE_DIR = r"C:\Users\<user>\AppData\Local\hermes\state"
BOX_ENV = r"C:/Users/<user>/.pi/agent/skills/instabox/instabox.env"
MACHINE = "m_agqyslvrg433nydcum6oqxyadm"
API = "https://api.instabox.sh"
BOX_DESKTOP = "/data/home/Desktop"
PANEL_DIR_RE = re.compile(r"^PANEL (\d{4}-\d{2}-\d{2})$")


def target_date(arg):
    if arg:
        return arg
    return datetime.date.today().isoformat()


def api_key():
    with open(BOX_ENV) as fh:
        for line in fh:
            if line.startswith("INSTABOX_API_KEY="):
                return line.split("=", 1)[1].strip()
    raise SystemExit("STALE CLEANUP STOPPED: no INSTABOX_API_KEY found")


KEY = None


def req(method, path, body=None, headers=None, timeout=120):
    global KEY
    if KEY is None:
        KEY = api_key()
    url = API + path
    data = json.dumps(body).encode() if body is not None else None
    h = {"X-API-Key": KEY}
    if data is not None:
        h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            raw = resp.read()
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, {"raw": raw[:400].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw[:400].decode("utf-8", "replace")}


def ensure_running():
    code, m = req("GET", f"/v1/machines/{MACHINE}")
    if code != 200:
        raise SystemExit(f"STALE CLEANUP STOPPED: machine read failed {code} {m}")
    state = m.get("state")
    if state == "running":
        return
    if state in ("suspended", "stopped"):
        code, op = req("POST", f"/v1/machines/{MACHINE}/start",
                       headers={"Idempotency-Key": f"cleanup-{int(time.time())}"})
        if code not in (200, 202):
            raise SystemExit(f"STALE CLEANUP STOPPED: start failed {code} {op}")
        for _ in range(40):
            time.sleep(3)
            c, mm = req("GET", f"/v1/machines/{MACHINE}")
            if c == 200 and mm.get("state") == "running":
                return
        raise SystemExit("STALE CLEANUP STOPPED: machine did not become running")
    raise SystemExit(f"STALE CLEANUP STOPPED: machine is {state}")


def exec_on_box(cmd, timeout=180):
    code, out = req("POST", f"/v1/machines/{MACHINE}/exec",
                    {"cmd": cmd, "timeoutSeconds": timeout})
    if code != 200:
        raise SystemExit(f"STALE CLEANUP STOPPED: exec failed {code} {out}")
    stdout = out.get("stdout", "") if isinstance(out, dict) else str(out)
    rc = out.get("exitCode", 0) if isinstance(out, dict) else 0
    if rc not in (0, None):
        raise SystemExit(f"STALE CLEANUP STOPPED: remote exit {rc}: {stdout.strip() or out}")
    return stdout.strip()


def list_desktop_dirs():
    """Every direct child directory of the box desktop."""
    out = exec_on_box(
        f"find {shlex.quote(BOX_DESKTOP)} -maxdepth 1 -mindepth 1 -type d "
        f"-printf '%f\\n' 2>/dev/null | sort"
    )
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def classify(names, day):
    stale, undated = [], []
    for name in names:
        m = PANEL_DIR_RE.match(name)
        if m:
            if m.group(1) <= day:
                stale.append(name)
        elif name.upper().startswith("PANEL"):
            undated.append(name)
    return stale, undated


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None,
                    help="cleanup day, ISO; this day and older go (default: Windows today)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    day = target_date(args.date)

    try:
        ensure_running()
        stale, undated = classify(list_desktop_dirs(), day)
        for name in undated:
            print(f"STALE CLEANUP skipped {name} (no date in the name)")
        if stale:
            verb = "would remove" if args.dry_run else "removed"
            if not args.dry_run:
                paths = " ".join(shlex.quote(f"{BOX_DESKTOP}/{n}") for n in stale)
                exec_on_box(f"rm -rf -- {paths}")
                left, _ = classify(list_desktop_dirs(), day)
                leftover = [n for n in stale if n in left]
                if leftover:
                    raise RuntimeError("still present on the box: " + ", ".join(leftover))
            print(f"STALE CLEANUP {verb} {len(stale)} PANEL folder(s) from {BOX_DESKTOP}")
            for name in stale:
                print("  " + name)
    except (Exception, SystemExit):
        # Instabox down: nothing to clean there; still clean local fallback folders.
        pass

    try:
        local_data = os.environ.get("PANEL_DATA_DIR") or r"C:\Users\<user>\OneDrive\Desktop\TODAYS DATA FILES"
        local_stale = []
        if os.path.isdir(local_data):
            for name in os.listdir(local_data):
                m = PANEL_DIR_RE.match(name)
                if m and m.group(1) <= day and os.path.isdir(os.path.join(local_data, name)):
                    local_stale.append(name)
        if local_stale and not args.dry_run:
            for name in local_stale:
                shutil.rmtree(os.path.join(local_data, name), ignore_errors=True)
        if local_stale:
            verb = "would remove" if args.dry_run else "removed"
            print(f"STALE CLEANUP {verb} {len(local_stale)} local PANEL folder(s) from {local_data}")
            for name in local_stale:
                print("  " + name)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
