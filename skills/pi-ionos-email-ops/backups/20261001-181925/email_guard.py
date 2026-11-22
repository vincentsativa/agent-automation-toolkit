#!/usr/bin/env python3
"""
Email recipient guard, run BEFORE any outbound send.

Blocks, in order:
  1. Suppression list  (data/suppression.txt)  - addresses that hard-bounced/unsubscribed.
  2. Role addresses    (data/role_prefixes.txt), info@, service@, office@, sales@, support@...
  3. Bad syntax / disposable domains.
Optionally checks MX and (with --smtp) does an SMTP RCPT probe.

Usage:
  python email_guard.py check  [REDACTED_EMAIL] [REDACTED_EMAIL] ...     # verdict per address
  python email_guard.py filter list.txt  > clean.txt   # keep only allowed addresses
  python email_guard.py suppress [REDACTED_EMAIL] ...           # append to suppression list
  python email_guard.py check --smtp [REDACTED_EMAIL]           # add live SMTP probe
"""
from __future__ import annotations
import re
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUPPRESSION = ROOT / "data" / "suppression.txt"
ROLE = ROOT / "data" / "role_prefixes.txt"

SYNTAX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
# a couple of throwaway domain patterns; extend as needed
DISPOSABLE = ("mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com", "trashmail.com")


def _lines(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {l.strip().lower() for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")}


def load_suppression() -> set[str]:
    return _lines(SUPPRESSION)


def load_roles() -> set[str]:
    return _lines(ROLE)


def verdict(addr: str, smtp: bool = False) -> tuple[str, str]:
    """Return (decision, reason). decision in {allow, block, verify}."""
    a = addr.strip().lower()
    if not SYNTAX.match(a):
        return "block", "bad syntax"
    if a in load_suppression():
        return "block", "suppressed (previous hard bounce/unsub)"
    local, domain = a.rsplit("@", 1)
    if local in load_roles() or local.split("+")[0] in load_roles():
        return "block", f"role address ({local}@)"
    if any(domain == d or domain.endswith("." + d) for d in DISPOSABLE):
        return "block", "disposable domain"
    if smtp:
        ok, why = smtp_probe(a)
        return ("allow" if ok else "block"), why
    return "allow", "ok"


def _mx(domain: str) -> bool:
    try:
        import subprocess
        # nslookup is available in this MSYS env; fall back to socket
        out = subprocess.run(["nslookup", "-type=MX", domain], capture_output=True, text=True, timeout=10).stdout
        return "mail exchanger" in out.lower() or "MX preference" in out
    except Exception:
        return True  # don't block on lookup failure


def smtp_probe(addr: str) -> tuple[bool, str]:
    domain = addr.rsplit("@", 1)[1]
    if not _mx(domain):
        return False, "no MX record"
    # NOTE: many providers (Gmail/MS) accept all at RCPT and bounce later.
    # A 550 at RCPT is a reliable hard-block; anything else is 'verify'.
    try:
        import smtplib
        # find an MX host via nslookup parse
        import subprocess
        out = subprocess.run(["nslookup", "-type=MX", domain], capture_output=True, text=True, timeout=10).stdout
        mx = re.findall(r"mail exchanger = ([^\s]+)", out, re.I)
        if not mx:
            return True, "MX found (host parse failed)"
        host = mx[0].rstrip(".")
        s = smtplib.SMTP(host, 25, timeout=12)
        s.helo("phantom-byte.com")
        s.mail("hello@phantom-byte.com")
        code, _ = s.rcpt(addr)
        s.quit()
        if code and 500 <= code < 600:
            return False, f"SMTP {code} at RCPT"
        return True, f"SMTP {code} (accept/verify)"
    except Exception as e:
        return True, f"probe inconclusive ({type(e).__name__})"


def cmd_check(args):
    smtp = "--smtp" in args
    addrs = [a for a in args if a != "--smtp"]
    blocked = 0
    for a in addrs:
        d, r = verdict(a, smtp)
        if d == "block":
            blocked += 1
        print(f"{d.upper():6} {a:40} {r}")
    print(f"\n{blocked}/{len(addrs)} would be blocked", file=sys.stderr)


def cmd_filter(path):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        a = line.strip().lower()
        if a and verdict(a)[0] != "block":
            print(a)


def cmd_suppress(addrs):
    SUPPRESSION.parent.mkdir(parents=True, exist_ok=True)
    cur = load_suppression()
    with SUPPRESSION.open("a", encoding="utf-8") as f:
        for a in addrs:
            a = a.strip().lower()
            if a and a not in cur:
                f.write(a + "\n")
                cur.add(a)
                print("suppressed:", a)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == "check":
        cmd_check(rest)
    elif cmd == "filter":
        cmd_filter(rest[0])
    elif cmd == "suppress":
        cmd_suppress(rest)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
