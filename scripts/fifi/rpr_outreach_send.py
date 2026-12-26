"""RPR OUTREACH STAGE - Fifi's cron script.

Vinny's order, 2026-12-14: the outreach is staged in IONOS, not sent straight
out of this machine. This stages up to sender.json daily_cap packets from the
newest scan run that actually holds packets, into the IONOS Scheduled folder
with a send time inside the 14:30-16:30 ET window, then reads every message
back off the folder before reporting.

The old version called rpr.py send-outreach --send (smtplib) and, worse, picked
the newest scan-* folder whether or not it held packets - which is why the
14:30 run on 2026-12-14 reported "no prepared packets" while 45 sat in the
18:43 run from the day before.
"""
import csv
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = Path(os.environ.get(
    "RPR_SKILL",
    r"C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\revenue-path-rescue"))
STAGE = SKILL / "scripts" / "rpr_stage_ionos.py"
CONFIG = SKILL / "config"
HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
OUT = HOME / "out" / "runs"

sys.path.insert(0, str(SKILL / "scripts"))
import outreach_ledger  # noqa: E402


def sender():
    return json.loads((CONFIG / "sender.json").read_text(encoding="utf-8"))


def run_with_packets():
    """Newest scan run that holds a packet for someone not already contacted."""
    emails_done, slugs_done = outreach_ledger.contacted()
    for p in sorted(OUT.glob("scan-*"), reverse=True):
        o = p / "outreach"
        if not o.is_dir():
            continue
        for folder in sorted(x for x in o.iterdir() if x.is_dir()):
            if folder.name in slugs_done:
                continue
            raw = folder / "email.txt"
            if not raw.exists():
                continue
            m = re.match(r"To: ([^\n]+)\n", raw.read_text(encoding="utf-8"))
            to = m.group(1).strip().lower() if m else ""
            if to and to in emails_done:
                continue
            return p
    return None


def already_staged(run_dir):
    log = run_dir / "stage_log.csv"
    if not log.exists():
        return set()
    with open(log, newline="", encoding="utf-8") as fh:
        return {(r.get("slug") or "").strip()
                for r in csv.DictReader(fh) if (r.get("status") or "") == "staged"}


def main():
    s = sender()
    window = s.get("send_window", {})
    start_s, end_s = window.get("start", "14:30"), window.get("end", "16:30")
    now = datetime.datetime.now()
    if now.strftime("%a") in ("Sat", "Sun"):
        return "RPR OUTREACH STAGE: weekend, nothing staged."
    if not (start_s <= now.strftime("%H:%M") <= end_s):
        return ("RPR OUTREACH STAGE: outside the %s-%s ET window, nothing staged."
                % (start_s, end_s))

    run_dir = run_with_packets()
    if run_dir is None:
        return "RPR OUTREACH STAGE: no scan run holds prepared packets, nothing staged."

    done = already_staged(run_dir)
    cap = s.get("daily_cap", 20)
    packets = [p for p in (run_dir / "outreach").iterdir()
               if p.is_dir() and p.name not in done]
    if not packets:
        return ("RPR OUTREACH STAGE: %s is fully staged already (%d in the log), "
                "nothing new staged." % (run_dir.name, len(done)))

    # First send slot inside the window, never in the past.
    lead = (now + datetime.timedelta(minutes=4)).strftime("%Y-%m-%dT%H:%M")
    start = max(lead[11:], start_s)
    start = "%sT%s" % (now.strftime("%Y-%m-%d"), start)
    limit = min(cap, len(packets))
    dry = os.environ.get("DRY", "0") == "1"

    cmd = [sys.executable, str(STAGE), "--run", run_dir.name,
           "--start", start, "--gap", "1", "--limit", str(limit)]
    if dry:
        cmd.append("--dry")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    out = (proc.stdout or "") + (proc.stderr or "")

    if dry:
        return ("RPR OUTREACH STAGE (dry): %s holds %d unstaged packet(s), window "
                "%s-%s ET, first slot %s\n%s"
                % (run_dir.name, len(packets), start_s, end_s, start, out[-600:]))

    staged = sum(1 for ln in out.splitlines() if ln.startswith("staged "))
    errors = [ln for ln in out.splitlines() if ln.startswith("ERROR ")]
    tail = [ln for ln in out.splitlines() if ln.startswith("OK   ") or ln.startswith("FAIL ")]
    if staged == 0 and not errors:
        return ("RPR OUTREACH STAGE - %s: nothing new staged (every packet "
                "already contacted)." % run_dir.name)
    readback = "PASS" if re_pass(tail) else "FAIL"
    lines = ["RPR OUTREACH STAGE - %s" % run_dir.name,
             "staged in IONOS Scheduled: %d of %d | send window %s-%s ET | read-back: %s"
             % (staged, limit, start, end_s, readback)]
    for e in errors[:3]:
        lines.append(e)
    bad = [t for t in tail if t.startswith("FAIL ")]
    for b in bad[:3]:
        lines.append(b)
    lines.append("review: IONOS > Scheduled. log: %s" % (run_dir / "stage_log.csv"))
    return "\n".join(lines)


def re_pass(lines):
    if not lines:
        return False
    if any(ln.startswith("FAIL ") for ln in lines):
        return False
    return all(ln.startswith("OK   ") for ln in lines)


if __name__ == "__main__":
    print(main())
