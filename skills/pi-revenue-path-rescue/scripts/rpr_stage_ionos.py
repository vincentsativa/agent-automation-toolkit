"""Stage RPR outreach packets into the IONOS Scheduled folder.

Replaces the direct-SMTP send path Vinny killed on 2026-12-14 ("stage the
fucking email right in ionos"). Same mechanism as money_ideas/schedule_drafts.py,
verified live there on 2026-09-22 against IONOS App Suite (Open-Xchange):

  1. POST /appsuite/api/login?action=login (form: name, password) -> session
  2. POST /appsuite/api/mail/compose?session=<s>&type=new (JSON [{}]) -> cid
  3. POST /appsuite/api/mail/compose/<cid>/send?session=<s>&force_json_response=true
     multipart, JSON payload carrying dateToSend=YYYYMMDDTHHMMSSZ (UTC)
     -> {"data": {"id": ..., "folderId": "default0/Scheduled"}}

Staging is not a send. Nothing leaves until IONOS fires the stored send time,
and the Scheduled folder is the record. Every staged message is read back off
the folder before this script calls it staged: recipient, From identity, send
time off X-OX-Date-To-Send, and the findings PDF present as a part.

Usage:
  python rpr_stage_ionos.py --run scan-20261213T184359Z --start 2026-12-14T14:40 --gap 2 --limit 20
  python rpr_stage_ionos.py --run ... --dry
"""
import argparse
import base64
import csv
import datetime
import email as _email
import html as _html
import imaplib
import json
import os
import re
import ssl
import sys
from pathlib import Path

import requests

import outreach_ledger

HERE = Path(__file__).resolve().parent
CONFIG = HERE.parent / "config"
HOME = Path(r"C:\Users\<user>\workspace\revenue-path-rescue")
OUT = HOME / "out" / "runs"
API = "https://email.ionos.com/appsuite/api"
IMAP_HOST = "imap.ionos.com"


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def read_env_value(key, path):
    txt = Path(path).read_text(encoding="utf-8", errors="replace")
    for line in txt.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k.startswith("export "):
            k = k[len("export "):].strip()
        if k == key:
            return v.strip().strip('"').strip("'")
    raise SystemExit("REFUSED: %s not found in %s" % (key, path))


def mail_password(sender):
    return read_env_value(sender["password_key"], sender["password_file"])


def ox_login(session, sender, password):
    r = session.post(API + "/login", params={"action": "login"},
                     data={"name": sender["from_address"], "password": password},
                     timeout=45)
    r.raise_for_status()
    j = r.json()
    if "session" not in j:
        raise SystemExit("REFUSED: login did not return a session")
    return j["session"]


def body_to_html(body):
    """Plain-text body -> HTML with the paragraph shape kept. The compose API
    collapses raw newlines into one block, which is what shipped unreadable on
    2026-09-22."""
    paras = [p.strip("\n") for p in body.strip().split("\n\n") if p.strip()]
    out = []
    for p in paras:
        out.append("<p>" + "<br>".join(_html.escape(x) for x in p.split("\n")) + "</p>")
    return "".join(out)


def stage_one(session, sid, sender, to_addr, subject, body, when_utc, pdf_path=None):
    r = session.post(API + "/mail/compose", params={"session": sid, "type": "new"},
                     data=json.dumps([{}]), headers={"Content-Type": "application/json"},
                     timeout=45)
    r.raise_for_status()
    cid = r.json()["data"]["id"]
    payload = {
        "from": [[sender.get("from_name", ""), sender["from_address"]]],
        "to": [["", to_addr]],
        "subject": subject,
        "content": body_to_html(body),
        "contentType": "text/html",
        "dateToSend": when_utc.strftime("%Y%m%dT%H%M%SZ"),
        "meta": {"type": "new"},
    }
    files = {"file_0": (None, "")}
    if pdf_path and Path(pdf_path).exists():
        up = session.post(API + "/mail/compose/%s/attachments" % cid,
                          params={"session": sid},
                          files={"file": (Path(pdf_path).name,
                                         Path(pdf_path).read_bytes(),
                                         "application/pdf")}, timeout=180)
        try:
            att = up.json()["data"]["attachments"][0]
        except Exception:
            return False, "upload failed %s: %s" % (up.status_code, up.text[:200])
        payload["attachments"] = [{
            "id": att["id"],
            "contentType": "application/pdf",
            "filename": Path(pdf_path).name,
        }]
    r2 = session.post(API + "/mail/compose/%s/send" % cid,
                      params={"session": sid, "force_json_response": "true"},
                      files=files, data={"JSON": json.dumps(payload)}, timeout=120)
    try:
        j = r2.json()
    except Exception:
        return False, "non-JSON %s: %s" % (r2.status_code, r2.text[:200])
    if "error" in j:
        return False, "%s: %s" % (j.get("code"), j.get("error_desc"))
    folder = (j.get("data") or {}).get("folderId", "")
    if not folder.endswith("Scheduled"):
        return False, "landed in %s instead of Scheduled" % folder
    return True, (j.get("data") or {}).get("id", "")


def fetch_scheduled(sender, password):
    """Read the Scheduled folder back. Returns {addr: [(msg, has_pdf), ...]}."""
    M = imaplib.IMAP4_SSL(IMAP_HOST, 993, ssl_context=ssl.create_default_context())
    M.login(sender["from_address"], password)
    M.select('"Scheduled"', readonly=True)
    st, ids = M.uid("SEARCH", None, "ALL")
    uids = ids[0].split() if ids and ids[0] else []
    got = {}
    for u in uids:
        st, d = M.uid("FETCH", u, "(BODY.PEEK[])")
        raw = None
        for part in d:
            if isinstance(part, tuple):
                raw = part[1]
        if raw is None:
            continue
        m = _email.message_from_bytes(raw)
        addr = (m.get("To") or "").strip().lower()
        has_pdf = any(part.get_content_type() == "application/pdf"
                      for part in m.walk())
        got.setdefault(addr, []).append((m, has_pdf))
    M.logout()
    return got


def verify(sender, password, expected):
    """expected: list of (when_utc, to_addr, subject, pdf_name)."""
    got = fetch_scheduled(sender, password)
    ok, lines = True, []
    for when, addr, subject, pdf in expected:
        entries = got.get(addr.lower(), [])
        if not entries:
            ok = False
            lines.append("FAIL %s: not in Scheduled" % addr)
            continue
        m, has_pdf = entries[-1]
        stored_from = m.get("From") or ""
        ms = m.get("X-OX-Date-To-Send")
        when_ok = False
        if ms:
            got_dt = datetime.datetime.fromtimestamp(int(ms) / 1000,
                                                     datetime.timezone.utc)
            when_ok = abs((got_dt - when).total_seconds()) < 120
        checks = {
            "from": sender["from_address"] in stored_from,
            "subject": (m.get("Subject") or "").strip() == subject,
            "send_time": when_ok,
            "pdf": has_pdf and pdf is not None,
        }
        bad = [k for k, v in checks.items() if not v]
        if bad:
            ok = False
            lines.append("FAIL %s: %s" % (addr, ", ".join(bad)))
        else:
            lines.append("OK   %s  send=%s  pdf=%s"
                         % (addr, got_dt.strftime("%Y-%m-%d %H:%M UTC"), has_pdf))
    return ok, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--start", required=True, help="local send start YYYY-MM-DDTHH:MM")
    ap.add_argument("--gap", type=int, default=2, help="minutes between sends")
    ap.add_argument("--limit", type=int, default=0, help="0 = sender.json daily_cap")
    ap.add_argument("--test-to", default=None,
                    help="stage a single copy to this address instead of the batch")
    ap.add_argument("--retest-staged", action="store_true",
                    help="ignore stage_log.csv and plan every packet again")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    sender = load_json(CONFIG / "sender.json")
    base = OUT / args.run / "outreach"
    packets = sorted([p for p in base.iterdir() if p.is_dir()]) if base.is_dir() else []
    if not packets:
        sys.exit("STOP: nothing prepared in %s" % base)
    limit = args.limit or sender.get("daily_cap", 20)
    limit = min(limit, sender.get("daily_cap", 20))

    start_naive = datetime.datetime.strptime(args.start, "%Y-%m-%dT%H:%M")
    offset = datetime.datetime.now().astimezone().utcoffset() or datetime.timedelta(0)
    slot = start_naive.replace(tzinfo=datetime.timezone(offset)).astimezone(
        datetime.timezone.utc)

    # Once per person, across every run: ledger + every run's stage/send log.
    emails_done, slugs_done = outreach_ledger.contacted()
    password = None
    if not args.dry:
        password = mail_password(sender)
        try:
            emails_done.update(a.lower() for a in fetch_scheduled(sender, password))
        except Exception as exc:
            sys.exit("STOP: cannot read Scheduled folder before staging: %s" % exc)

    plan = []
    skipped = 0
    planned_emails, planned_slugs = set(), set()
    log_path = OUT / args.run / "stage_log.csv"
    rows = []
    if log_path.exists() and not args.retest_staged:
        with open(log_path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    staged_already = {(r.get("slug") or "").strip()
                      for r in rows if (r.get("status") or "") == "staged"}
    for folder in packets:
        if len(plan) >= (1 if args.test_to else limit):
            break
        if folder.name in staged_already or folder.name in slugs_done or folder.name in planned_slugs:
            print("SKIP %s -> already contacted" % folder.name)
            skipped += 1
            continue
        raw_path = folder / "email.txt"
        if not raw_path.exists():
            continue
        raw = raw_path.read_text(encoding="utf-8")
        m = re.match(r"To: ([^\n]+)\nSubject: ([^\n]+)\n\n(.*)", raw, re.S)
        if not m:
            continue
        to = m.group(1).strip()
        if args.test_to:
            to = args.test_to
        if to.lower() in emails_done or to.lower() in planned_emails:
            print("SKIP %s -> %s already contacted" % (folder.name, to))
            skipped += 1
            continue
        pdf = folder / (folder.name + ".pdf")
        plan.append((slot, folder.name, to, m.group(2).strip(), m.group(3),
                     pdf if pdf.exists() else None))
        planned_emails.add(to.lower())
        planned_slugs.add(folder.name)
        slot += datetime.timedelta(minutes=args.gap)

    if not plan:
        if skipped:
            print("Nothing new staged: %d packet(s) already contacted" % skipped)
            return 0
        sys.exit("STOP: no readable packet in %s" % base)
    if args.dry:
        for when, slug, to, subject, body, pdf in plan:
            print("[dry] %s -> %s at %s pdf=%s"
                  % (slug, to, when.strftime("%Y-%m-%d %H:%M UTC"), bool(pdf)))
        print("nothing staged")
        return 0

    password = password or mail_password(sender)
    session = requests.Session()
    sid = ox_login(session, sender, password)

    def write_log(path, log_rows):
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["timestamp", "run_id", "slug", "recipient",
                                               "send_at_utc", "status", "detail"])
            w.writeheader()
            w.writerows(log_rows)

    log_path = OUT / args.run / "stage_log.csv"
    done, failed, expected = 0, 0, []
    for when, slug, to, subject, body, pdf in plan:
        ok, detail = stage_one(session, sid, sender, to, subject, body, when, pdf)
        rows.append({"timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                     "run_id": args.run, "slug": slug, "recipient": to,
                     "send_at_utc": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "status": "staged" if ok else "error", "detail": detail})
        if ok:
            done += 1
            outreach_ledger.record(to, slug, args.run, "staged", detail)
            expected.append((when, to, subject, pdf.name if pdf else None))
            print("staged %s -> %s for %s" % (
                slug, to, when.astimezone().strftime("%Y-%m-%d %H:%M %Z")))
        else:
            failed += 1
            print("ERROR %s -> %s: %s" % (slug, to, detail))
        write_log(log_path, rows)

    ok, lines = verify(sender, password, expected)
    for line in lines:
        print(line)
    print("%d staged, %d errors | read-back: %s | log: %s"
          % (done, failed, "PASS" if ok else "FAIL", log_path))
    return 0 if (ok and not failed) else 1


if __name__ == "__main__":
    sys.exit(main())
