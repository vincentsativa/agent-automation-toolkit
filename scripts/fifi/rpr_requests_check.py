"""RPR FREE CHECK REQUESTS - Fifi's cron script.

Reads the notices the contact form sends to hello@phantom-byte.com, runs the
public pre-check on each new request, and prints what was measured. A clean site
gets "no failure found" and no sheet.
"""
import csv
import subprocess
import sys
from pathlib import Path

RPR = Path(r"C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\revenue-path-rescue\scripts\rpr.py")
HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
STATE = HOME / "state"


def run(*args, timeout=None):
    proc = subprocess.run([sys.executable, str(RPR), *args], capture_output=True, text=True, timeout=timeout)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def read(path):
    if not path.exists() or path.stat().st_size == 0:
        return []
    return list(csv.DictReader(open(path, newline="", encoding="utf-8")))


def main():
    rc, out, err = run("requests", timeout=900)
    if rc != 0:
        return "RPR FREE CHECK REQUESTS: inbox read failed.\n%s" % ((err or out)[-500:])

    incoming = read(STATE / "requests_incoming.csv")
    processed_path = STATE / "requests_processed.csv"
    processed = {r["key"] for r in read(processed_path)} if processed_path.exists() else set()
    new = [r for r in incoming if r.get("key") not in processed]
    lines = ["RPR FREE CHECK REQUESTS", "new requests: %d" % len(new)]
    if not new:
        return "\n".join(lines + ["nothing to check"])

    for req in new:
        rc, out, err = run("check-site", "--url", req["website"], "--name", req["business_name"] or "Requested site",
                           timeout=1800)
        result = (out or "").strip().splitlines()
        codes = next((l for l in result if l.startswith("codes:")), "codes: not recorded")
        failed = rc != 0
        lines.append("%s -> %s%s" % (req["website"], codes, " (check failed)" if failed else ""))
        row = {"key": req["key"], "business_name": req["business_name"], "website": req["website"],
               "email": req["email"], "received": req["received"], "result": codes,
               "handled_at": __import__("datetime").datetime.utcnow().isoformat(timespec="seconds")}
        rows = read(processed_path)
        rows.append(row)
        header = ["key", "business_name", "website", "email", "received", "result", "handled_at"]
        processed_path.parent.mkdir(parents=True, exist_ok=True)
        with open(processed_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=header)
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in header})
    lines.append("sheets for measured failures are in out\\runs\\check-*\\sheets")
    lines.append("nothing was sent to the requester: reply by hand after reading the sheet")
    return "\n".join(lines)


if __name__ == "__main__":
    print(main())
