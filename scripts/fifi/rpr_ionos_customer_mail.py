"""RPR IONOS CUSTOMER MAIL - helper for Fifi's hourly customer-mail job.

Reads the hello@phantom-byte.com inbox for mail about Revenue Path Rescue or
Email Deliverability Rescue, hands the message to the agent, and saves the
agent's reply into the IONOS Drafts folder. It never sends anything: sending is
Vinny's click.

    python rpr_ionos_customer_mail.py list                    new customer mail, as JSON
    python rpr_ionos_customer_mail.py --save-draft UID FILE   reply body in FILE -> Drafts
    python rpr_ionos_customer_mail.py --skip UID              not customer mail, remember it
    python rpr_ionos_customer_mail.py --check                 folder and login state

Handled mail is remembered by Message-ID in
C:\\Users\\<user>\\workspace\\revenue-path-rescue\\state\\ionos_mail_seen.json, so the
same message is never drafted twice.
"""
import email
import imaplib
import json
import re
import sys
import time
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import parseaddr, getaddresses
from pathlib import Path

HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
STATE = HOME / "state"
SEEN_FILE = STATE / "ionos_mail_seen.json"
IONOS_ENV = Path(r"\\wsl.localhost\Ubuntu\home\vincent\.config\phantombyte\mailer.env")
USER = "hello@phantom-byte.com"
DRAFTS = "Drafts"

SKIP_SENDERS = (
    "no-reply@", "noreply@", "mailer-daemon", "postmaster@", "dmarc@", "abuse@",
    "paypal.com", "service@paypal", "notifications@", "notification@", "newsletter@",
    "google.com", "accounts.google.com", "ionos.com", "ionos.de", "wordpress@",
    "wordpress.com", "wordpress.org", "jetpack", "stripe.com", "mailerlite",
    "agentmail.to", "agentmail.", "@agentmail",
)
SKIP_SUBJECTS = (
    "dmarc aggregate", "report domain", "undelivered", "delivery status notification",
    "mail delivery failed", "returned mail", "automatic reply", "out of office",
    "read:", "receipt", "scheduled maintenance", "your invoice", "your bill",
)
OFFER_RPR = ("revenue path", "booking path", "book button", "booking widget",
             "calendly", "acuity", "square booking", "mindbody", "boulevard")
OFFER_EDR = ("deliverability", "spf", "dkim", "dmarc", "goes to spam", "in the spam",
             "email authentication", "sending domain", "emails bouncing")


def env_value(path, key):
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8-sig", errors="replace").split("\n"):
        line = line.strip().rstrip("\r")
        if line.startswith("export "):
            line = line[7:].strip()
        if line.startswith(key + "="):
            v = line.split("=", 1)[1].strip().strip('"').strip("'")
            return v or None
    return None


def login():
    pw = env_value(IONOS_ENV, "PHANTOMBYTE_SMTP_PASS")
    if not pw:
        raise SystemExit("STOP: no IONOS password in %s" % IONOS_ENV)
    conn = imaplib.IMAP4_SSL("imap.ionos.com", 993)
    conn.login(USER, pw)
    return conn


def decode(value):
    try:
        return str(make_header(decode_header(value or "")))
    except Exception:
        return value or ""


def body_text(msg, limit=4000):
    plain, html = "", ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if part.get("Content-Disposition", "").startswith("attachment"):
                continue
            payload = part.get_payload(decode=True) or b""
            text = payload.decode(part.get_content_charset() or "utf-8", "replace")
            if ctype == "text/plain":
                plain += text
            elif ctype == "text/html":
                html += text
    else:
        payload = msg.get_payload(decode=True) or b""
        text = payload.decode(msg.get_content_charset() or "utf-8", "replace")
        if msg.get_content_type() == "text/html":
            html = text
        else:
            plain = text
    body = plain
    if not body.strip() and html:
        body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
        body = re.sub(r"<br\s*/?>|</p>", "\n", body, flags=re.I)
        body = re.sub(r"<[^>]+>", " ", body)
        body = (body.replace("&nbsp;", " ").replace("&amp;", "&")
                    .replace("&lt;", "<").replace("&gt;", ">").replace("&#39;", "'")
                    .replace("&quot;", '"'))
    body = re.sub(r"[ \t]+", " ", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip()[:limit]


def classify(subject, body):
    blob = (subject + " " + body).lower()
    rpr = any(k in blob for k in OFFER_RPR)
    edr = any(k in blob for k in OFFER_EDR)
    if rpr and not edr:
        return "revenue-path-rescue"
    if edr and not rpr:
        return "email-deliverability-rescue"
    if rpr and edr:
        return "both"
    return "unknown"


def is_automated(sender, subject):
    s = sender.lower()
    if USER in s:
        return True
    if any(x in s for x in SKIP_SENDERS):
        return True
    sub = subject.lower()
    return any(x in sub for x in SKIP_SUBJECTS)


def msg_key(msg, uid=b"", hdr_only=False):
    """Stable dedup key. Message-ID when present; otherwise hash uid+date+from+subject.

    Some bulk senders ship no Message-ID, which made --skip a no-op and the same
    mail reappear on every hourly run.
    """
    mid = (msg.get("Message-ID") or "").strip()
    if mid:
        return mid
    import hashlib
    uid_s = uid.decode() if isinstance(uid, bytes) else str(uid)
    parts = [uid_s, (msg.get("Date") or "").strip(), msg.get("From") or "", msg.get("Subject") or ""]
    return "noid:" + hashlib.sha1("|".join(parts).encode("utf-8", "replace")).hexdigest()


def load_seen():
    return json.loads(SEEN_FILE.read_text(encoding="utf-8")) if SEEN_FILE.exists() else []


def save_seen(seen):
    SEEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    SEEN_FILE.write_text(json.dumps(seen[-1000:], indent=2), encoding="utf-8")


def cmd_check():
    conn = login()
    typ, boxes = conn.list()
    names = []
    for raw in boxes:
        line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
        tail = line.rsplit(" ", 1)[-1].strip().strip('"')
        if tail:
            names.append(tail)
    typ, data = conn.select("INBOX", readonly=True)
    print("login: OK as %s" % USER)
    print("folders: %s" % ", ".join(names))
    print("INBOX messages: %s" % (data[0].decode() if data and data[0] else "0"))
    print("drafts folder present: %s" % (DRAFTS in [n.strip() for n in names]))
    print("handled messages remembered: %d" % len(load_seen()))
    conn.logout()
    return 0


def cmd_list(limit=8, days=10):
    from datetime import datetime, timedelta, timezone
    conn = login()
    conn.select("INBOX", readonly=True)
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%d-%b-%Y")
    typ, data = conn.uid("SEARCH", None, "SINCE", since)
    seen = load_seen()
    out = []
    for uid in reversed(data[0].split()):
        if len(out) >= limit:
            break
        typ, raw = conn.uid("FETCH", uid, "(RFC822)")
        if typ != "OK" or not raw or not raw[0]:
            continue
        msg = email.message_from_bytes(raw[0][1])
        sender = decode(msg.get("From"))
        subject = decode(msg.get("Subject"))
        mid = msg_key(msg, uid)
        if mid in seen:
            continue
        if is_automated(sender, subject):
            continue
        body = body_text(msg)
        out.append({
            "uid": uid.decode(),
            "message_id": mid,
            "from": sender,
            "reply_to": decode(msg.get("Reply-To")) or sender,
            "subject": subject,
            "date": decode(msg.get("Date")),
            "offer": classify(subject, body),
            "body": body,
            "has_attachments": any(p.get("Content-Disposition", "").startswith("attachment")
                                   for p in msg.walk()),
        })
    conn.logout()
    if not out:
        print('{"wakeAgent": false}')
        return 0
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_save_draft(uid, body_file):
    body = Path(body_file).read_text(encoding="utf-8", errors="replace").strip()
    if not body:
        raise SystemExit("STOP: the draft body file is empty")
    conn = login()
    conn.select("INBOX", readonly=True)
    typ, raw = conn.uid("FETCH", uid, "(RFC822)")
    if typ != "OK" or not raw or not raw[0]:
        raise SystemExit("STOP: message uid %s not found" % uid)
    original = email.message_from_bytes(raw[0][1])
    subject = decode(original.get("Subject"))
    if not subject.lower().startswith("re:"):
        subject = "Re: " + subject
    sender = decode(original.get("From"))
    reply_to = decode(original.get("Reply-To")) or sender
    to_addr = parseaddr(reply_to)[1] or parseaddr(sender)[1]
    msg = EmailMessage()
    msg["From"] = "Vinny Barreca <%s>" % USER
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg["In-Reply-To"] = (original.get("Message-ID") or "").strip()
    msg["References"] = (original.get("Message-ID") or "").strip()
    msg.set_content(body)
    typ, resp = conn.append(DRAFTS, r"(\Draft)", imaplib.Time2Internaldate(time.time()),
                            msg.as_bytes())
    if typ != "OK":
        raise SystemExit("STOP: appending the draft failed: %s" % (resp,))
    seen = load_seen()
    mid = msg_key(original, uid)
    if mid and mid not in seen:
        seen.append(mid)
        save_seen(seen)
    conn.logout()
    print("draft saved to %s: to %s, subject %r (nothing was sent)" % (DRAFTS, to_addr, subject))
    return 0


def cmd_skip(uid):
    conn = login()
    conn.select("INBOX", readonly=True)
    typ, raw = conn.uid("FETCH", uid, "(BODY.PEEK[HEADER])")
    mid = ""
    if typ == "OK" and raw and raw[0]:
        hdr_bytes = raw[0][1] if isinstance(raw[0], tuple) else b""
        hdr_msg = email.message_from_bytes(hdr_bytes)
        mid = msg_key(hdr_msg, uid)
    seen = load_seen()
    if mid and mid not in seen:
        seen.append(mid)
        save_seen(seen)
    conn.logout()
    print("marked handled, no draft: uid %s" % uid)
    return 0


def main():
    args = sys.argv[1:]
    if not args:
        args = ["list"]
    if args[0] == "--check":
        return cmd_check()
    if args[0] == "--save-draft":
        if len(args) < 3:
            raise SystemExit("usage: --save-draft UID FILE")
        return cmd_save_draft(args[1], args[2])
    if args[0] == "--skip":
        return cmd_skip(args[1])
    if args[0] == "list":
        return cmd_list()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
