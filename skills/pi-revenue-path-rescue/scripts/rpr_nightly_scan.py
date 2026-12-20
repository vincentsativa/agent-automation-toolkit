"""RPR NIGHTLY SCAN - Fifi's cron script.

selftest -> scan to 20 qualified -> findings -> confirm -> prepare packets.
When the pool is empty the script refills it itself: collect the next
metro/category in the expansion order (config/query.json + config/categories.csv),
enrich it, then scan again. Tried combos are kept in
state/rpr_collected_combos.json so a combo is never collected twice.
Sends nothing. Prints the numbers it measured, nothing else.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

RPR = Path(r"C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\revenue-path-rescue\scripts\rpr.py")
SKILL = Path(r"C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\revenue-path-rescue")
CONFIG = SKILL / "config"
HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
OUT = HOME / "out" / "runs"
STATE = HOME / "state"
COMBOS_FILE = STATE / "rpr_collected_combos.json"


def combo_orders():
    """All US states from config/query.json, then all categories from config/categories.csv."""
    q = json.loads((CONFIG / "query.json").read_text(encoding="utf-8"))
    metros = list(q["metros"].keys())
    cats = []
    with open(CONFIG / "categories.csv", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cats.append(row["name"])
    return metros, cats


METRO_ORDER, CATEGORY_ORDER = combo_orders()
MAX_COLLECTS = len(METRO_ORDER) * len(CATEGORY_ORDER)


def run(*args, timeout=None):
    cmd = [sys.executable, str(RPR), *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def tried():
    if COMBOS_FILE.exists():
        try:
            data = json.loads(COMBOS_FILE.read_text(encoding="utf-8"))
            return set(data.get("tried", []))
        except Exception:
            pass
    return set()


def mark_tried(key):
    t = tried()
    t.add(key)
    STATE.mkdir(parents=True, exist_ok=True)
    COMBOS_FILE.write_text(
        json.dumps({"tried": sorted(t)}, indent=2), encoding="utf-8")


def next_combo():
    t = tried()
    for metro in METRO_ORDER:
        for cat in CATEGORY_ORDER:
            key = "%s/%s" % (metro, cat)
            if key not in t:
                return metro, cat, key
    return None


def qualified_in(run_id):
    path = OUT / run_id / "results.csv"
    if not path.exists():
        return 0
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    return sum(1 for r in rows if (r.get("qualified") or "").lower() == "true")


def qualified_with_contact_in(run_id):
    path = OUT / run_id / "results.csv"
    if not path.exists():
        return 0
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    return sum(1 for r in rows
               if (r.get("qualified") or "").lower() == "true"
               and (r.get("contact") or "").strip())


def all_queued_packets():
    n, newest = 0, None
    for run in sorted(OUT.glob("scan-*")):
        d = run / "outreach"
        if d.exists():
            c = sum(1 for p in d.iterdir() if p.is_dir())
            if c:
                n, newest = c, run.name
    return n, newest


def main():
    rc, out, err = run("selftest", timeout=1800)
    if rc != 0:
        detail = [l for l in ((out or "") + "\n" + (err or "")).splitlines() if l.strip()]
        return "\n".join(["RPR NIGHTLY SCAN: stopped at the fixture suite."] +
                         detail[-8:] +
                         ["Nothing was scanned and nothing was sent."])

    fresh_all = []
    total_qualified = 0
    total_contact = 0
    collects = 0
    lines = []

    while total_contact < 20:
        before = {p.name for p in OUT.glob("scan-*")}
        rc, out, err = run("scan", "--target-qualified", "20", "--batch-size", "50",
                           timeout=None)
        if rc != 0:
            return "RPR NIGHTLY SCAN: scan failed.\n%s" % ((err or out)[-700:])
        fresh = sorted({p.name for p in OUT.glob("scan-*")} - before)
        fresh_all += fresh
        total_qualified += sum(qualified_in(r) for r in fresh)
        total_contact += sum(qualified_with_contact_in(r) for r in fresh)
        if total_contact >= 20:
            break
        combo = next_combo()
        if combo is None or collects >= MAX_COLLECTS:
            break
        metro, cat, key = combo
        collects += 1
        rc, cout, cerr = run("collect", "--metro", metro, "--category", cat, timeout=900)
        if rc != 0:
            lines.append("collect %s failed: %s" % (key, (cerr or cout)[-300:].strip()))
            mark_tried(key)
            continue
        rc, eout, eerr = run("enrich", timeout=900)
        mark_tried(key)
        if rc != 0:
            lines.append("enrich %s failed: %s" % (key, (eerr or eout)[-300:].strip()))
            continue
        lines.append("refilled from %s" % key)

    if not fresh_all:
        n, newest = all_queued_packets()
        lines = [
            "RPR NIGHTLY SCAN: no new row was measured tonight (pool empty and no next combo left).",
            "packets already queued: %d%s" % (n, " in %s" % newest if newest else ""),
            "Nothing was scanned and nothing was sent.",
        ]
        return "\n".join(lines)

    run_ids = []
    for run_id in fresh_all:
        if qualified_with_contact_in(run_id) == 0:
            continue
        run_ids.append(run_id)
        run("findings", "--run", run_id, timeout=1800)
        run("confirm", "--run", run_id, timeout=3600)
        run("prepare-outreach", "--run", run_id, timeout=600)

    rows_n = qualified = sheets_n = blocked = confirmed_n = packets = 0
    blocked_lines = []
    for run_id in run_ids:
        rows = list(csv.DictReader(open(OUT / run_id / "results.csv", newline="", encoding="utf-8")))
        rows_n += len(rows)
        qualified += sum(1 for r in rows if (r.get("qualified") or "").lower() == "true")
        sheets_dir = OUT / run_id / "sheets"
        if sheets_dir.exists():
            sheets_n += len(list(sheets_dir.glob("*.pdf")))
            bl = sheets_dir / "SHEET_BLOCKED.log"
            if bl.exists():
                blocked_lines += bl.read_text(encoding="utf-8").splitlines()
        conf_path = HOME / "state" / "confirmed" / ("%s.json" % run_id)
        if conf_path.exists():
            confirmed_n += len(json.loads(conf_path.read_text(encoding="utf-8")).get("confirmed", []))
        outreach = OUT / run_id / "outreach"
        if outreach.exists():
            packets += sum(1 for p in outreach.iterdir() if p.is_dir())
    blocked = len(blocked_lines)

    head = ["RPR NIGHTLY SCAN - %s" % ", ".join(run_ids) if run_ids else
            "RPR NIGHTLY SCAN - %s" % ", ".join(fresh_all),
            "rows measured: %d | qualified: %d | qualified with an email: %d" % (
                rows_n, qualified, total_contact),
            "sheets written: %d | blocked: %d" % (sheets_n, blocked),
            "confirmed on a second scan: %d" % confirmed_n,
            "outreach packets prepared: %d" % packets,
            "sent: 0 (this job never sends)"]
    if lines:
        head += lines
    if blocked_lines:
        head.append("blocked: " + "; ".join(l.split("\t")[0] for l in blocked_lines[:5]))
    return "\n".join(head)


if __name__ == "__main__":
    try:
        print(main())
    except Exception as exc:
        print("RPR NIGHTLY SCAN crashed: %s" % repr(exc)[:400])
        raise
