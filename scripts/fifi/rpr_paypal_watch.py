"""RPR PAYPAL WATCH - Fifi's hourly cron script.

Looks for a new PayPal payment notice and says so on Telegram. Prints nothing
when there is nothing new, so an hourly run stays quiet.

Mailboxes, in order:
  1. Gmail, if C:\\Users\\<user>\\.config\\phantombyte\\gmail.env exists and holds
     GMAIL_USER and GMAIL_APP_PASSWORD (an app password, 16 characters, made at
     https://myaccount.google.com/apppasswords with 2-step verification on).
  2. The IONOS box hello@phantom-byte.com, in case PayPal receipts land there too.

Every message it has already reported is remembered by its Message-ID, so the
same payment is never announced twice.

    python rpr_paypal_watch.py --check     show what is configured, scan nothing
    python rpr_paypal_watch.py             scan and print only news
"""
import email
import imaplib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header
from pathlib import Path

HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
STATE = HOME / "state"
SEEN_FILE = STATE / "paypal_seen.json"
NO_CRED_MARKER = STATE / "paypal_no_gmail_notice_sent"
GMAIL_ENV = Path(r"C:\Users\<user>\.config\phantombyte\gmail.env")
IONOS_ENV = Path(r"\\wsl.localhost\Ubuntu\home\vincent\.config\phantombyte\mailer.env")

PAYPAL_SUBJECTS = (
    "you've received", "youve received", "payment received", "you received a payment",
    "payment from", "sent you", "you have money", "invoice paid", "you've got money",
    "receipt for your payment", "transaction receipt", "money received",
)


def env_value(path, key):
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except Exception:
        return None
    for line in text.split("\n"):
        line = line.strip().rstrip("\r")
        if line.startswith("export "):
            line = line[7:].strip()
        if line.startswith(key + "="):
            v = line.split("=", 1)[1].strip().strip('"').strip("'")
            return v or None
    return None


def gmail_login():
    user = env_value(GMAIL_ENV, "GMAIL_USER")
    pw = env_value(GMAIL_ENV, "GMAIL_APP_PASSWORD")
    if not (user and pw):
        return None, None
    conn = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    conn.login(user, pw)
    return conn, user


def ionos_login():
    user = "hello@phantom-byte.com"
    pw = env_value(IONOS_ENV, "PHANTOMBYTE_SMTP_PASS")
    if not pw:
        return None, None
    conn = imaplib.IMAP4_SSL("imap.ionos.com", 993)
    conn.login(user, pw)
    return conn, user


def decode(value):
    try:
        return str(make_header(decode_header(value or "")))
    except Exception:
        return value or ""


def body_text(msg, limit=1200):
    text = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True) or b""
                text += payload.decode(part.get_content_charset() or "utf-8", "replace")
    else:
        payload = msg.get_payload(decode=True) or b""
        text = payload.decode(msg.get_content_charset() or "utf-8", "replace")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:limit]


def looks_like_payment(subject, sender, body):
    s = subject.lower()
    if "paypal" not in sender.lower() and "paypal" not in s:
        return False
    return any(k in s for k in PAYPAL_SUBJECTS)


def scan(account_name, conn, since_days=3):
    found = []
    try:
        conn.select("INBOX", readonly=True)
    except Exception:
        return found
    since = (datetime.now(timezone.utc) - timedelta(days=since_days)).strftime("%d-%b-%Y")
    try:
        typ, data = conn.uid("SEARCH", None, "SINCE", since)
    except Exception:
        return found
    if typ != "OK":
        return found
    for uid in data[0].split():
        typ, raw = conn.uid("FETCH", uid, "(RFC822)")
        if typ != "OK" or not raw or not raw[0]:
            continue
        msg = email.message_from_bytes(raw[0][1])
        sender = decode(msg.get("From"))
        subject = decode(msg.get("Subject"))
        mid = (msg.get("Message-ID") or "").strip() or "%s|%s|%s" % (sender, subject, msg.get("Date", ""))
        if not looks_like_payment(subject, sender, ""):
            continue
        found.append({
            "account": account_name,
            "message_id": mid,
            "from": sender,
            "subject": subject,
            "date": msg.get("Date", ""),
            "body": body_text(msg, 700),
        })
    return found


def main():
    check_only = "--check" in sys.argv
    STATE.mkdir(parents=True, exist_ok=True)
    seen = json.loads(SEEN_FILE.read_text(encoding="utf-8")) if SEEN_FILE.exists() else []

    have_gmail = bool(env_value(GMAIL_ENV, "GMAIL_USER") and env_value(GMAIL_ENV, "GMAIL_APP_PASSWORD"))
    if check_only:
        print("gmail.env:      %s" % (str(GMAIL_ENV) if GMAIL_ENV.exists() else "MISSING"))
        print("gmail login:    %s" % ("configured" if have_gmail else "NOT configured"))
        print("ionos fallback: %s" % ("configured" if env_value(IONOS_ENV, "PHANTOMBYTE_SMTP_PASS") else "missing"))
        print("payments already reported: %d" % len(seen))
        if have_gmail:
            conn, _ = gmail_login()
            conn.logout()
            print("gmail login:    OK")
        return 0

    news = []
    try:
        conn, user = gmail_login()
        if conn:
            # first successful Gmail login after a missing credential: say so once,
            # so a silent hour is never mistaken for "watching Gmail"
            if NO_CRED_MARKER.exists():
                NO_CRED_MARKER.unlink()
                print("Gmail connected: the PayPal watch now reads %s every hour." % user)
            news += scan("gmail:%s" % user, conn)
            conn.logout()
        elif not NO_CRED_MARKER.exists():
            NO_CRED_MARKER.write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")
            print("RPR PAYPAL WATCH: no Gmail app password on this machine yet.\n"
                  "Create one at myaccount.google.com/apppasswords and save it as\n"
                  "%s\nGMAIL_USER=[REDACTED_EMAIL]\nGMAIL_APP_PASSWORD=the16chars\n"
                  "Until then this job only watches the IONOS mailbox." % GMAIL_ENV)
    except Exception as exc:
        print("RPR PAYPAL WATCH: Gmail login failed (%s). Nothing reported." % str(exc)[:120])

    try:
        conn, user = ionos_login()
        if conn:
            news += scan("ionos:%s" % user, conn)
            conn.logout()
    except Exception as exc:
        if not news:
            print("RPR PAYPAL WATCH: IONOS login failed (%s). Nothing reported." % str(exc)[:120])

    fresh = [n for n in news if n["message_id"] not in seen]
    if not fresh:
        return 0

    for n in fresh:
        print("PAYPAL PAYMENT FOUND (%s)" % n["account"])
        print("From: %s" % n["from"])
        print("Subject: %s" % n["subject"])
        print("Date: %s" % n["date"])
        print("---")
        print(n["body"][:600])
        print("=== end ===")
        seen.append(n["message_id"])
    SEEN_FILE.write_text(json.dumps(seen[-500:], indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
