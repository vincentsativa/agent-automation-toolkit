"""RPR NIGHTLY SCAN - Fifi's cron script.

selftest -> scan to 20 qualified -> findings -> confirm -> prepare packets.
Sends nothing. Prints the numbers it measured, nothing else.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

RPR = Path(r"C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\revenue-path-rescue\scripts\rpr.py")
HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
OUT = HOME / "out" / "runs"


def run(*args, timeout=None):
    cmd = [sys.executable, str(RPR), *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def newest_scan():
    runs = sorted([p for p in OUT.glob("scan-*") if (p / "results.csv").exists()])
    return runs[-1].name if runs else None


def queued_packets():
    n, newest = 0, None
    for run in sorted(OUT.glob("scan-*")):
        d = run / "outreach"
        if d.exists():
            c = sum(1 for p in d.iterdir() if p.is_dir())
            if c:
                n, newest = c, run.name
    return n, newest


def main():
    lines = []
    rc, out, err = run("selftest", timeout=1800)
    if rc != 0:
        fails = [l for l in (out or "").splitlines() if l.startswith("FAIL")]
        return "\n".join(["RPR NIGHTLY SCAN: stopped at the fixture suite."] + fails[-6:] +
                         ["Nothing was scanned and nothing was sent."])

    before = {p.name for p in OUT.glob("scan-*")}
    rc, out, err = run("scan", "--target-qualified", "20", "--batch-size", "50", timeout=None)
    if rc != 0:
        return "RPR NIGHTLY SCAN: scan failed.\n%s" % ((err or out)[-700:])

    fresh = sorted({p.name for p in OUT.glob("scan-*")} - before)
    if not fresh:
        n, newest = queued_packets()
        return "\n".join([
            "RPR NIGHTLY SCAN: the pool is exhausted, no row was measured tonight.",
            "packets already queued: %d%s" % (n, " in %s" % newest if newest else ""),
            "the source needs a collect before the next scan can qualify anyone",
            "Nothing was scanned and nothing was sent."])

    run_id = fresh[-1]
    if not run_id:
        return "RPR NIGHTLY SCAN: scan produced no results file.\n%s" % out[-500:]

    run("findings", "--run", run_id, timeout=1800)
    run("confirm", "--run", run_id, timeout=3600)
    run("prepare-outreach", "--run", run_id, timeout=600)

    rows = list(csv.DictReader(open(OUT / run_id / "results.csv", newline="", encoding="utf-8")))
    qualified = [r for r in rows if (r.get("qualified") or "").lower() == "true"]
    sheets = list((OUT / run_id / "sheets").glob("*.pdf")) if (OUT / run_id / "sheets").exists() else []
    outreach = OUT / run_id / "outreach"
    packets = [p for p in outreach.iterdir() if p.is_dir()] if outreach.exists() else []
    blocked = OUT / run_id / "sheets" / "SHEET_BLOCKED.log"
    blocked_lines = blocked.read_text(encoding="utf-8").splitlines() if blocked.exists() else []
    conf_path = HOME / "state" / "confirmed" / ("%s.json" % run_id)
    confirmed = json.loads(conf_path.read_text(encoding="utf-8")).get("confirmed", []) \
        if conf_path.exists() else []

    lines += [
        "RPR NIGHTLY SCAN - %s" % run_id,
        "rows measured: %d | qualified: %d | high/medium: %d/%d" % (
            len(rows), len(qualified),
            sum(1 for r in qualified if r.get("severity") == "high"),
            sum(1 for r in qualified if r.get("severity") == "medium")),
        "sheets written: %d | blocked: %d" % (len(sheets), len(blocked_lines)),
        "confirmed on a second scan: %d" % len(confirmed),
        "outreach packets prepared: %d" % len(packets),
        "sent: 0 (this job never sends)",
    ]
    if blocked_lines:
        lines.append("blocked: " + "; ".join(l.split("\t")[0] for l in blocked_lines[:5]))
    return "\n".join(lines)


if __name__ == "__main__":
    try:
        print(main())
    except Exception as exc:
        print("RPR NIGHTLY SCAN crashed: %s" % repr(exc)[:400])
        raise
