#!/usr/bin/env python3
"""
IONOS Mail reader (IMAP), read-only diagnostics for hello@phantom-byte.com.

IONOS has NO REST API for mailbox/bounce/send data. The ONLY way to read the
mailbox is IMAP (imap.ionos.com:993) or the Webmail UI. This script does IMAP.

Commands:
  python ionos_mail.py folders
  python ionos_mail.py sends [YYYY-MM-DD]     # messages in Sent on a date (default today)
  python ionos_mail.py inbox [YYYY-MM-DD]     # messages in Inbox on a date
  python ionos_mail.py bounces [YYYY-MM-DD]   # parse mailer-daemon bounces -> recipients + reason
  python ionos_mail.py bounces --all          # all bounces ever in Inbox

Credentials resolution (first hit wins):
  1. env IONOS_MAIL_USER / IONOS_MAIL_PASS
  2. secrets.json next to this file's parent dir (chmod 600)

stdlib only.
"""
from __future__ import annotations
import email
import imaplib
import json
import os
import ssl
import sys
from datetime import datetime
from email.header import decode_header
from email.utils import parsedate_to_datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOST = "imap.ionos.com"
PORT = 993


def _creds() -> tuple[str, str]:
    u = os.environ.get("IONOS_MAIL_USER")
    p = os.environ.get("IONOS_MAIL_PASS")
    if u and p:
        return u, p
    sec = ROOT / "secrets.json"
    if sec.exists():
        d = json.loads(sec.read_text(encoding="utf-8"))
        return d["user"], d["pass"]
    raise SystemExit("No IONOS mail credentials. Set IONOS_MAIL_USER/IONOS_MAIL_PASS or create secrets.json")


def connect(readonly: bool = True) -> imaplib.IMAP4_SSL:
    user, pw = _creds()
    M = imaplib.IMAP4_SSL(HOST, PORT, ssl_context=ssl.create_default_context())
    M.login(user, pw)
    return M


def dec(s) -> str:
    if not s:
        return ""
    out = ""
    for t, enc in decode_header(s):
        out += t.decode(enc or "utf-8", "replace") if isinstance(t, bytes) else t
    return out


def _is_date(datestr, want: str) -> bool:
    if not want:
        return True
    try:
        return parsedate_to_datetime(datestr).strftime("%Y-%m-%d") == want
    except Exception:
        return False


def cmd_folders():
    M = connect()
    for d in M.list()[1]:
        print(d.decode(errors="replace"))
    M.logout()


def _list_box(M, box: str, want_date: str):
    M.select(f'"{box}"', readonly=True)
    # SPEED (2026-10-23): date window in the SEARCH, not a full-box fetch.
    if want_date:
        from datetime import date, timedelta
        d0 = date.fromisoformat(want_date)
        crit = '(SINCE "%s" BEFORE "%s")' % (d0.strftime("%d-%b-%Y"), (d0 + timedelta(days=1)).strftime("%d-%b-%Y"))
    else:
        crit = "ALL"
    typ, data = M.search(None, crit)
    ids = data[0].split()
    for i in ids:
        typ, d = M.fetch(i, "(BODY.PEEK[HEADER.FIELDS (DATE FROM TO SUBJECT)])")
        m = email.message_from_bytes(d[0][1])
        if not _is_date(m.get("Date"), want_date):
            continue
        print(f"{dec(m.get('Date'))[:31]:31} | {dec(m.get('From'))[:42]:42} -> {dec(m.get('To')):60} | {dec(m.get('Subject')):70}")


def cmd_sends(day: str):
    M = connect()
    _list_box(M, "Sent Items", day)
    M.logout()


def cmd_inbox(day: str):
    M = connect()
    _list_box(M, "INBOX", day)
    M.logout()


def parse_bounce(raw: bytes) -> dict:
    m = email.message_from_bytes(raw)
    out = {"date": m.get("Date"), "final_recipient": "", "status": "", "orig_from": "", "orig_subj": ""}
    for p in m.walk():
        ct = p.get_content_type()
        if ct == "message/delivery-status":
            for sub in p.get_payload():
                if sub.get("Final-Recipient"):
                    out["final_recipient"] = sub.get("Final-Recipient").replace("rfc822;", "").strip()
                if sub.get("Status"):
                    out["status"] = sub.get("Status")
                if sub.get("Diagnostic-Code"):
                    out["diag"] = sub.get("Diagnostic-Code")
        if ct == "text/rfc822-headers":
            h = p.get_payload()
            hdr = email.message_from_string(h if isinstance(h, str) else h.decode("utf-8", "replace"))
            out["orig_from"] = hdr.get("From")
            out["orig_subj"] = hdr.get("Subject")
    return out


def cmd_bounces(day: str):
    M = connect()
    M.select("INBOX", readonly=True)
    # A DSN can come from mailer-daemon@, postmaster@, or a provider's own
    # daemon (secureserver.net, googlemail.com, ...), so we do NOT filter on
    # From; we keep anything that carries a Final-Recipient.
    # SPEED (2026-10-23): search the date window server-side instead of
    # fetching every message in the box. "ALL" + RFC822 fetch took >5 min on a
    # mailbox of this size; SINCE/BEFORE touches one day and returns in seconds.
    if day and day != "--all":
        from datetime import date, timedelta
        d0 = date.fromisoformat(day)
        crit = '(SINCE "%s" BEFORE "%s")' % (d0.strftime("%d-%b-%Y"), (d0 + timedelta(days=1)).strftime("%d-%b-%Y"))
    else:
        crit = "ALL"
    typ, data = M.search(None, crit)
    seen = []
    for i in data[0].split():
        typ, d = M.fetch(i, "(RFC822)")
        b = parse_bounce(d[0][1])
        if not _is_date(b["date"], day if day != "--all" else ""):
            continue
        if b["final_recipient"]:
            seen.append(b)
            print(f"{b['final_recipient']:42} | {b['status']:6} | {dec(str(b['orig_subj']))[:45]}")
    print(f"\n{len(seen)} bounce recipients")
    M.logout()


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    arg = sys.argv[2] if len(sys.argv) > 2 else datetime.now().strftime("%Y-%m-%d")
    if cmd == "folders":
        cmd_folders()
    elif cmd == "sends":
        cmd_sends(arg)
    elif cmd == "inbox":
        cmd_inbox(arg)
    elif cmd == "bounces":
        cmd_bounces(arg)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
