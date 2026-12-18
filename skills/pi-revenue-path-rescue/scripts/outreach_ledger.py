"""Global once-per-recipient ledger for Revenue Path Rescue outreach.

Vinny, 2026-12-15: "lets make sure we are only sending people the revenue path
rescue email once." Keyed by recipient email (lowercase) AND slug/domain.

Sources, all read together:
  - state/outreach_ledger.csv, written immediately after each staged/sent
    message (flush + fsync) so a crashed or restarted run cannot queue the same
    person twice
  - every run's stage_log.csv (status staged) and send_log.csv (status sent)

That backfills the 40 recipients already staged on 2026-12-14/15 without a
migration step.
"""
import csv
import datetime
import os
from pathlib import Path

HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
OUT = HOME / "out" / "runs"
STATE = HOME / "state"
LEDGER = STATE / "outreach_ledger.csv"
FIELDS = ["timestamp", "run_id", "slug", "recipient", "status", "detail"]


def _rows(path):
    if not path.exists():
        return []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except Exception:
        return []


def contacted():
    """Return (emails, slugs) already staged or sent for RPR across all runs."""
    emails, slugs = set(), set()

    def add(recipient, slug):
        e = (recipient or "").strip().lower()
        s = (slug or "").strip()
        if e:
            emails.add(e)
        if s:
            slugs.add(s)

    for r in _rows(LEDGER):
        if (r.get("status") or "") in ("staged", "sent"):
            add(r.get("recipient"), r.get("slug"))
    for log_name, ok in (("stage_log.csv", ("staged",)),
                         ("send_log.csv", ("sent",))):
        for run in sorted(OUT.glob("scan-*")):
            for r in _rows(run / log_name):
                if (r.get("status") or "") in ok:
                    add(r.get("recipient"), r.get("slug"))
    return emails, slugs


def record(recipient, slug, run_id, status, detail=""):
    """Append one row and flush it to disk before the next message is staged."""
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    new = not LEDGER.exists()
    with open(LEDGER, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "run_id": run_id,
            "slug": slug,
            "recipient": (recipient or "").strip().lower(),
            "status": status,
            "detail": detail,
        })
        fh.flush()
        os.fsync(fh.fileno())
