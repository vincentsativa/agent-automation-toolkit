"""rpr.py - the one command line that drives Revenue Path Rescue.

Runs on the Windows machine. Every real scan happens on the InstaBox machine
"freemachine"; this file only sends commands over the HTTPS API and stores what
comes back. Nothing here fills a form, submits a booking or takes a payment.

Subcommands: push selftest collect enrich scan status pull findings confirm
prepare-outreach send-outreach verify-contacts requests retest changesheet doctor
"""
import argparse
import base64
import csv
import gzip
import io
import json
import math
import os
import re
import shlex
import smtplib
import ssl
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

BASE = "https://api.instabox.sh"
MACHINE = "m_agqyslvrg433nydcum6oqxyadm"
REMOTE_ROOT = "/data/workspace/revenue-path-rescue"

SKILL_DIR = Path(__file__).resolve().parent.parent
CONFIG = SKILL_DIR / "config"
LOCAL_ROOT = Path(os.environ.get("RPR_HOME", r"C:\Users\<user>\workspace\revenue-path-rescue"))
STATE = LOCAL_ROOT / "state"
OUT = LOCAL_ROOT / "out"

KEY_CANDIDATES = [
    Path(r"C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\devops\instabox\instabox.env"),
    Path(r"C:\Users\<user>\.pi\agent\skills\instabox\instabox.env"),
]

RAW_ORDER = ["osm_id", "osm_type", "business_name", "phone", "email", "website",
             "contact_website", "address", "lat", "lon", "category",
             "osm_check_date", "collected_at"]
PATH_ORDER = ["business_name", "website", "revenue_path_url", "platform", "contact",
              "expected", "cms", "contact_source", "slug", "osm_id"]


# --------------------------------------------------------------------------- key
def read_key(path=None):
    """The exact parse rules in the build plan, including the failure cases."""
    candidates = [Path(path)] if path else KEY_CANDIDATES
    file_path = next((p for p in candidates if p.exists()), None)
    if file_path is None:
        sys.exit("STOP: no instabox.env found at %s" % " or ".join(str(p) for p in candidates))
    raw = file_path.read_text(encoding="utf-8-sig")
    value = None
    for line in raw.split("\n"):
        line = line.rstrip("\r").strip().strip("\u00a0\t ")
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if not line.startswith("INSTABOX_API_KEY"):
            continue
        if "=" not in line:
            continue
        value = line.split("=", 1)[1].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1].strip()
        break
    if value is None:
        sys.exit("STOP: no INSTABOX_API_KEY line in %s" % file_path)
    if not value:
        sys.exit("STOP: INSTABOX_API_KEY is empty in %s" % file_path)
    if re.search(r"[\s\"']", value) or any(ord(c) > 127 for c in value):
        sys.exit("STOP: INSTABOX_API_KEY still contains whitespace, a quote or a non-ASCII character after parsing %s" % file_path)
    return value


# --------------------------------------------------------------------------- api
class Box:
    def __init__(self):
        self.key = read_key()

    def call(self, method, path, body=None, headers=None, raw=False, timeout=120):
        url = path if path.startswith("http") else BASE + path
        data = None
        hdrs = {"X-API-Key": self.key}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        if headers:
            hdrs.update(headers)
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = resp.read()
                if raw:
                    return resp.status, payload
                return resp.status, json.loads(payload.decode("utf-8")) if payload else {}
        except urllib.error.HTTPError as exc:
            payload = exc.read().decode("utf-8", "replace")
            try:
                err = json.loads(payload).get("error", {})
            except Exception:
                err = {"code": "http_%s" % exc.code, "message": payload[:300]}
            if exc.code == 401:
                sys.exit("STOP: the box API rejected the key (%s). Nothing was retried." % err.get("code"))
            return exc.code, err
        except urllib.error.URLError as exc:
            sys.exit("STOP: cannot reach the InstaBox API: %s" % exc)

    # --- machine
    def machine(self):
        code, body = self.call("GET", "/v1/machines/%s" % MACHINE)
        if code != 200:
            sys.exit("STOP: machine read failed: %s" % body)
        return body

    def ensure_running(self, quiet=False):
        m = self.machine()
        state = m.get("state")
        if state in ("running", "suspended"):
            if not quiet:
                print("box: %s (%s)" % (state, m.get("name")))
            return m
        if state == "stopped":
            print("box: stopped, starting it")
            code, body = self.call("POST", "/v1/machines/%s/start" % MACHINE,
                                   {}, headers={"Idempotency-Key": "start-%d" % int(time.time() * 1000)})
            if code not in (200, 202):
                sys.exit("STOP: start refused: %s" % body)
            for _ in range(40):
                time.sleep(3)
                if self.machine().get("state") == "running":
                    return self.machine()
            sys.exit("STOP: the box did not reach running within 2 minutes")
        if state in ("cooldown", "error", "deleting"):
            retry = m.get("cooldownUntil") or "unknown"
            sys.exit("STOP: machine state %s, retry after %s" % (state, retry))
        if state in ("starting", "resuming", "suspending", "stopping", "creating"):
            for _ in range(40):
                time.sleep(3)
                if self.machine().get("state") == "running":
                    return self.machine()
            sys.exit("STOP: machine stuck in %s" % state)
        sys.exit("STOP: unexpected machine state %s" % state)

    # --- exec / files
    def exec(self, cmd, timeout=300, check=True):
        code, body = self.call("POST", "/v1/machines/%s/exec" % MACHINE,
                               {"cmd": cmd, "timeoutSeconds": min(int(timeout), 600)}, timeout=timeout + 30)
        if code != 200:
            if check:
                sys.exit("STOP: exec failed (%s): %s" % (code, body))
            return 1, "", json.dumps(body)
        out = body.get("stdout") or ""
        err = body.get("stderr") or ""
        rc = body.get("exitCode", body.get("exit_code", 0))
        if check and rc not in (0, None):
            sys.exit("STOP: command exited %s\n%s\n%s" % (rc, out[-2000:], err[-2000:]))
        return rc, out, err

    def get_file(self, remote):
        q = urllib.parse.urlencode({"path": remote})
        code, body = self.call("GET", "/v1/machines/%s/files?%s" % (MACHINE, q))
        if code != 200:
            return None
        if body.get("type") == "file" and not body.get("binary"):
            return body.get("content") or ""
        return None

    def list_dir(self, remote):
        q = urllib.parse.urlencode({"path": remote})
        code, body = self.call("GET", "/v1/machines/%s/files?%s" % (MACHINE, q))
        if code != 200:
            return []
        return body.get("entries") or []

    def put_bytes(self, remote, payload, parents=True):
        url = "%s/v1/machines/%s/files?%s" % (BASE, MACHINE, urllib.parse.urlencode(
            {"path": remote, "parents": "true" if parents else "false"}))
        req = urllib.request.Request(url, data=payload, method="PUT",
                                     headers={"X-API-Key": self.key,
                                              "Content-Type": "application/octet-stream"})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return 200 <= resp.status < 300
        except urllib.error.HTTPError as exc:
            print("upload failed %s: %s" % (exc.code, exc.read().decode("utf-8", "replace")[:300]))
            return False

    def put_text(self, remote, text):
        return self.put_bytes(remote, text.encode("utf-8"))

    def download_binary(self, remote, local, chunk=480000):
        rc, out, err = self.exec("stat -c%%s %s" % shlex.quote(remote), check=False)
        try:
            size = int((out or "0").strip().splitlines()[0])
        except Exception:
            print("cannot size %s: %s" % (remote, err[-200:]))
            return False
        total_b64 = math.ceil(size * 4 / 3) + 8
        parts = []
        for start in range(1, total_b64 + 1, chunk):
            end = start + chunk - 1
            rc, out, err = self.exec("base64 -w0 %s | cut -c%d-%d" % (shlex.quote(remote), start, end))
            parts.append(out.strip())
        data = base64.b64decode("".join(parts))
        Path(local).parent.mkdir(parents=True, exist_ok=True)
        Path(local).write_bytes(data)
        return len(data) == size


# --------------------------------------------------------------------------- helpers
def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def now_id():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def read_csv(path):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_csv(path, rows, header):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in header})


def box_cd(sub):
    return "cd %s/code/box && %s" % (REMOTE_ROOT, sub)


def ensure_remote_dirs(box):
    box.exec("mkdir -p %s/code %s/data/runs" % (REMOTE_ROOT, REMOTE_ROOT))


def read_env_value(name, file_path):
    path = Path(file_path)
    if not path.exists():
        sys.exit("STOP: %s not found (needed for %s)" % (file_path, name))
    for line in path.read_text(encoding="utf-8-sig").split("\n"):
        line = line.strip().rstrip("\r")
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("STOP: %s not in %s" % (name, file_path))


# --------------------------------------------------------------------------- commands
def cmd_push(box, args):
    ensure_remote_dirs(box)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for rel in ("box", "config"):
            root = SKILL_DIR / rel
            for path in root.rglob("*"):
                if path.is_file() and "__pycache__" not in str(path):
                    tar.add(str(path), arcname=str(Path("code") / rel / path.relative_to(root)))
    payload = buf.getvalue()
    if not box.put_bytes("%s/upload.tar.gz" % REMOTE_ROOT, payload):
        sys.exit("STOP: push failed")
    box.exec("cd %s && rm -rf code && mkdir -p code && tar xzf upload.tar.gz -C . "
             "&& rm -f upload.tar.gz && ls code/box | head -20" % REMOTE_ROOT)
    print("pushed %d bytes to %s/code" % (len(payload), REMOTE_ROOT))
    return 0


def remote_run_dir(run_id):
    return "%s/data/runs/%s" % (REMOTE_ROOT, run_id)


def cmd_selftest(box, args):
    box.ensure_running()
    cmd_push(box, args)
    print("running the fixture suite on the box (no real site is opened)")
    rc, out, err = box.exec(box_cd("python3 selftest.py"), timeout=600, check=False)
    print(out)
    if err.strip():
        print(err[-4000:], file=sys.stderr)
    return 2 if rc != 0 else 0


def cmd_collect(box, args):
    box.ensure_running()
    ensure_remote_dirs(box)
    data = "%s/data" % REMOTE_ROOT
    rc, out, err = box.exec(box_cd(
        "python3 enrich.py collect --metro %s --category %s --out %s/prospects_raw.csv"
        % (args.metro, args.category, data)), timeout=600, check=False)
    print(out)
    if rc != 0:
        sys.exit("STOP: collect failed on the box (rc=%s)\n%s" % (rc, (err or out)[-1000:]))
    raw = box.get_file("%s/prospects_raw.csv" % data)
    if raw is None:
        sys.exit("STOP: prospects_raw.csv was not written on the box\n%s" % err[-1000:])
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "prospects_raw.csv").write_text(raw, encoding="utf-8")
    rows = read_csv(STATE / "prospects_raw.csv")
    print("pulled %d prospect rows to %s" % (len(rows), STATE / "prospects_raw.csv"))
    return 0


def cmd_enrich(box, args):
    box.ensure_running()
    data = "%s/data" % REMOTE_ROOT
    rc, out, err = box.exec(box_cd(
        "python3 enrich.py enrich --raw %s/prospects_raw.csv --out %s/prospects.csv "
        "--workers 8 --timeout 15" % (data, data)), timeout=600, check=False)
    print(out)
    if rc != 0:
        sys.exit("STOP: enrich failed on the box (rc=%s)\n%s" % (rc, (err or out)[-1000:]))
    funnel = box.get_file("%s/funnel.json" % data)
    rows = box.get_file("%s/prospects.csv" % data)
    if rows is None:
        sys.exit("STOP: prospects.csv was not written\n%s" % err[-1000:])
    (STATE / "prospects.csv").write_text(rows, encoding="utf-8")
    if funnel:
        (STATE / "funnel.json").write_text(funnel, encoding="utf-8")
        print("funnel: %s" % funnel.replace("\n", " "))
    print("pulled %d scan-ready rows to %s" % (len(read_csv(STATE / "prospects.csv")), STATE / "prospects.csv"))
    return 0


def start_run(box, rows, tag, platforms=None):
    run_id = "%s-%s" % (tag, now_id())
    run = remote_run_dir(run_id)
    box.exec("mkdir -p %s/evidence" % run)
    header = PATH_ORDER
    local_input = STATE / ("input-%s.csv" % run_id)
    write_csv(local_input, rows, header)
    if not box.put_text("%s/input.csv" % run, local_input.read_text(encoding="utf-8")):
        sys.exit("STOP: could not upload the run input")
    plat = "--platforms %s" % platforms if platforms else ""
    box.exec("cd %s/code/box && nohup python3 runner.py --run-dir %s --input %s/input.csv %s "
             "> %s/run.log 2>&1 & echo $! > %s/pid"
             % (REMOTE_ROOT, run, run, plat, run, run))
    print("run %s started with %d rows" % (run_id, len(rows)))
    return run_id, run


def poll_run(box, run_id, run, poll=25, quiet=False):
    started = time.time()
    last = ""
    while True:
        done = box.get_file("%s/DONE" % run)
        if done:
            info = json.loads(done)
            print("DONE %s: %s" % (run_id, json.dumps(info)))
            return info
        results = box.get_file("%s/results.csv" % run)
        if results:
            count = max(0, len(results.strip().splitlines()) - 1)
            if not quiet and count != last:
                print("  %d rows measured (%.0fs elapsed)" % (count, time.time() - started))
                last = count
        time.sleep(poll)


def pull_run(box, run_id, with_evidence=False):
    run = remote_run_dir(run_id)
    dest = OUT / "runs" / run_id
    dest.mkdir(parents=True, exist_ok=True)
    results = box.get_file("%s/results.csv" % run)
    if results:
        (dest / "results.csv").write_text(results, encoding="utf-8")
    log = box.get_file("%s/run.log" % run)
    if log:
        (dest / "run.log").write_text(log, encoding="utf-8")
    if with_evidence:
        for entry in box.list_dir("%s/evidence" % run):
            if entry.get("type") != "dir":
                continue
            slug = entry["name"]
            for name in ("desktop.png", "mobile.png", "desktop_full.png", "mobile_full.png",
                         "network.json", "dom.json"):
                remote = "%s/evidence/%s/%s" % (run, slug, name)
                local = dest / "evidence" / slug / name
                if name.endswith(".png"):
                    box.download_binary(remote, str(local))
                else:
                    text = box.get_file(remote)
                    if text is not None:
                        local.parent.mkdir(parents=True, exist_ok=True)
                        local.write_text(text, encoding="utf-8")
    sheets = OUT / "runs" / run_id / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    for entry in box.list_dir("%s/sheets" % run):
        if entry.get("type") == "file" and entry["name"].endswith(".pdf"):
            box.download_binary("%s/sheets/%s" % (run, entry["name"]),
                                str(sheets / entry["name"]))
    count = len(read_csv(dest / "results.csv"))
    print("pulled %d result rows to %s" % (count, dest))
    return dest


def cmd_scan(box, args):
    box.ensure_running()
    rows = read_csv(STATE / "prospects.csv")
    if not rows:
        sys.exit("STOP: no prospects.csv locally; run collect and enrich first")
    target = args.target_qualified
    total_qualified = 0
    while True:
        remaining = [r for r in rows if r["slug"] not in _measured_slugs()]
        if not remaining:
            print("pool used up: no unmeasured rows left")
            break
        batch = remaining[:args.batch_size]
        run_id, run = start_run(box, batch, "scan")
        poll_run(box, run_id, run)
        dest = pull_run(box, run_id)
        got = read_csv(dest / "results.csv")
        total_qualified += sum(
            1 for r in got if (r.get("qualified") or "").lower() == "true")
        print("qualified total so far: %d (target %d)" % (total_qualified, target))
        if total_qualified >= target:
            print("target reached: %d qualified" % total_qualified)
            break
    return 0


def _all_result_rows():
    rows = []
    runs = OUT / "runs"
    if runs.exists():
        for run in sorted(runs.iterdir()):
            if (run / "results.csv").exists():
                rows.extend(read_csv(run / "results.csv"))
    return rows


def _measured_slugs():
    return {r["slug"] for r in _all_result_rows()}


def _qualified_rows():
    return [r for r in _all_result_rows() if (r.get("qualified") or "").lower() == "true"]


def cmd_status(box, args):
    m = box.machine()
    print("box: %s state=%s oomKills=%s maxRunMinutes=%s" % (
        m.get("name"), m.get("state"), m.get("oomKills"), m.get("maxRunMinutes")))
    runs = sorted(OUT.rglob("results.csv"))
    if not runs:
        print("no local runs yet")
        return 0
    latest = runs[-1]
    run_dir = latest.parent
    rows = read_csv(latest)
    qualified = [r for r in rows if (r.get("qualified") or "").lower() == "true"]
    print("latest run: %s  rows=%d qualified=%d" % (run_dir.name, len(rows), len(qualified)))
    log = run_dir / "run.log"
    if log.exists():
        print("\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-8:]))
    return 0


def cmd_pull(box, args):
    box.ensure_running()
    pull_run(box, args.run, with_evidence=args.evidence)
    return 0


def cmd_findings(box, args):
    box.ensure_running()
    run_id = args.run
    run = remote_run_dir(run_id)
    rc, out, err = box.exec(box_cd("python3 revenue_path_findings.py --run-dir %s --config ../config" % run),
                            timeout=600, check=False)
    print(out)
    if err.strip():
        print(err[-2000:], file=sys.stderr)
    sheets = OUT / "runs" / run_id / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    got = 0
    for entry in box.list_dir("%s/sheets" % run):
        if entry.get("type") == "file" and entry["name"].endswith(".pdf"):
            if box.download_binary("%s/sheets/%s" % (run, entry["name"]), str(sheets / entry["name"])):
                got += 1
    print("pulled %d sheets to %s" % (got, sheets))
    return 0


def cmd_confirm(box, args):
    box.ensure_running()
    first = cmd_first_run_rows(args.run)
    qualified = [r for r in first if (r.get("qualified") or "").lower() == "true"]
    if not qualified:
        sys.exit("STOP: that run has no qualified rows to confirm")
    rows = [{k: r.get(k, "") for k in PATH_ORDER} for r in qualified]
    run_id, run = start_run(box, rows, "confirm")
    poll_run(box, run_id, run)
    dest = pull_run(box, run_id)
    second = {r["slug"]: r for r in read_csv(dest / "results.csv")}
    confirmed = []
    print("\ncode comparison")
    for r in qualified:
        s = second.get(r["slug"])
        same = s and ({c.strip() for c in s["defect_codes"].split(";")} &
                      {c.strip() for c in r["defect_codes"].split(";")})
        print("%-40s first=%-40s second=%s" % (r["slug"], r["defect_codes"], s["defect_codes"] if s else "MISSING"))
        if same:
            confirmed.append(r["slug"])
    hist = STATE / "confirmed"
    hist.mkdir(parents=True, exist_ok=True)
    (hist / ("%s.json" % args.run)).write_text(json.dumps({"run": args.run, "confirm_run": run_id,
                                                           "confirmed": confirmed}, indent=2), encoding="utf-8")
    print("\nconfirmed %d of %d; only these move to outreach" % (len(confirmed), len(qualified)))
    return 0


def cmd_first_run_rows(run_id):
    if not run_id:
        runs = sorted((OUT / "runs").glob("scan-*/results.csv"))
        if not runs:
            sys.exit("STOP: no scan run found locally")
        run_id = runs[-1].parent.name
    path = OUT / "runs" / run_id / "results.csv"
    if not path.exists():
        sys.exit("STOP: %s not pulled locally; run pull --run %s" % (path, run_id))
    return read_csv(path)


def _confirmed_for(run_id):
    """The confirmed slug list for one scan run. Each run keeps its own file so a
    later confirm on another run cannot wipe this one's list."""
    per_run = STATE / "confirmed" / ("%s.json" % run_id)
    if per_run.exists():
        return json.loads(per_run.read_text(encoding="utf-8"))["confirmed"]
    legacy = STATE / "confirmed.json"
    if legacy.exists():
        data = json.loads(legacy.read_text(encoding="utf-8"))
        if data.get("run") == run_id:
            return data["confirmed"]
    return None


EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


def _valid_email(value):
    """A single address or nothing. Anything else is a scrape artefact and is
    never allowed into a packet or an SMTP envelope."""
    return bool(EMAIL_RE.match((value or "").strip()))


def _suppressed_addresses():
    """Addresses that a real RCPT probe called DEAD, or that were suppressed by hand.
    Nothing is ever sent to one of these; the check is here, in the send path,
    not only in the verifier."""
    path = STATE / "suppression.tsv"
    if not path.exists():
        return set()
    return {l.split("\t")[0].strip().lower()
            for l in path.read_text(encoding="utf-8").splitlines() if l.strip()}


def cmd_prepare_outreach(box, args):
    offer = load_json(CONFIG / "offer.json")
    runs = sorted((OUT / "runs").glob("scan-*/results.csv"))
    if not args.run and not runs:
        sys.exit("STOP: no scan run found locally")
    run_id = args.run or runs[-1].parent.name
    rows = [r for r in cmd_first_run_rows(run_id) if (r.get("qualified") or "").lower() == "true"]
    confirmed = _confirmed_for(run_id)
    if confirmed is None:
        sys.exit("STOP: run %s has no confirmed list; run confirm --run %s first" % (run_id, run_id))
    rows = [r for r in rows if r["slug"] in confirmed]
    base = OUT / "runs" / run_id / "outreach"
    base.mkdir(parents=True, exist_ok=True)
    suppressed = _suppressed_addresses()
    built, skipped, suppressed_n, bad_n = 0, 0, 0, 0
    for r in rows:
        if not r.get("contact"):
            skipped += 1
            continue
        if r["contact"].strip().lower() in suppressed:
            print("suppressed %s -> %s (no packet prepared)" % (r["slug"], r["contact"]))
            suppressed_n += 1
            continue
        if not _valid_email(r["contact"]):
            print("bad contact %s -> %r (no packet prepared)" % (r["slug"], r["contact"]))
            bad_n += 1
            continue
        folder = base / r["slug"]
        folder.mkdir(parents=True, exist_ok=True)
        kind = "booking" if r.get("expected") == "widget" else "contact"
        codes = [c.strip() for c in r["defect_codes"].split(";") if c.strip()]
        defect_sentence = _defect_sentence(codes, r)
        body = (offer["body_template"]
                .replace("{business_name}", r["business_name"])
                .replace("{path_kind}", kind)
                .replace("{measured_defect}", defect_sentence)
                .replace("${price}", "$%s" % offer["repair_price"])
                .replace("{retest_promise}", offer.get("retest_promise", "").replace("${price}", "$%s" % offer["repair_price"])))
        text = "To: %s\nSubject: %s\n\n%s\n" % (r["contact"], offer["subject"], body)
        (folder / "email.txt").write_text(text, encoding="utf-8")
        sheet = OUT / "runs" / run_id / "sheets" / ("%s.pdf" % r["slug"])
        if not sheet.exists():
            print("no sheet for %s yet; run findings first" % r["slug"])
            skipped += 1
            continue
        (folder / (r["slug"] + ".pdf")).write_bytes(sheet.read_bytes())
        built += 1
    print("prepared %d packets in %s (%d skipped: no contact or no sheet, %d suppressed, %d bad address)"
          % (built, base, skipped, suppressed_n, bad_n))
    print("nothing was sent")
    return 0


def _defect_sentence(codes, row):
    """The plain sentence for each code plus the value it rests on, taken from
    this row's own notes (which the scanner wrote from the measurement)."""
    table = load_json(CONFIG / "defect_table.json")["codes"]
    notes = row.get("notes") or ""
    sentences, measured = [], []
    for c in codes:
        entry = table.get(c) or {}
        if entry.get("test"):
            sentences.append(entry["test"])
        m = re.search(r"(?:desktop|mobile) %s: ([^|]+)" % re.escape(c), notes)
        if m:
            measured.append(m.group(1).strip())
    text = " ".join(sentences)
    if measured:
        text += " Measured: %s." % "; ".join(dict.fromkeys(measured))
    return text


def cmd_send_outreach(box, args):
    sender = load_json(CONFIG / "sender.json")
    run_id = args.run or sorted((OUT / "runs").glob("scan-*/outreach"))[-1].parent.name
    base = OUT / "runs" / run_id / "outreach"
    packets = sorted([p for p in base.iterdir() if p.is_dir()]) if base.exists() else []
    if not packets:
        sys.exit("STOP: nothing prepared in %s" % base)
    rows = {r["slug"]: r for r in cmd_first_run_rows(run_id)}
    log_path = OUT / "runs" / run_id / "send_log.csv"
    already = {r.get("slug") for r in read_csv(log_path) if (r.get("status") or "") == "sent"}
    import outreach_ledger
    emails_done, slugs_done = outreach_ledger.contacted()
    suppressed = _suppressed_addresses()
    sent = 0
    limit = min(args.limit or sender.get("daily_cap", 20), sender.get("daily_cap", 20))
    for folder in packets:
        if sent >= limit:
            print("daily cap reached (%d)" % limit)
            break
        slug = folder.name
        if slug in already or slug in slugs_done:
            print("skip already contacted %s" % slug)
            continue
        email_txt = folder / "email.txt"
        if not email_txt.exists():
            continue
        raw = email_txt.read_text(encoding="utf-8")
        m = re.match(r"To: ([^\n]+)\nSubject: ([^\n]+)\n\n(.*)", raw, re.S)
        if not m:
            continue
        to, subject, body = m.group(1).strip(), m.group(2).strip(), m.group(3)
        if to.lower() in emails_done:
            print("skip already contacted %s -> %s" % (slug, to))
            continue
        if not _valid_email(to):
            print("bad recipient %s -> %r" % (slug, to))
            continue
        if to.lower() in suppressed:
            print("suppressed %s -> %s" % (slug, to))
            continue
        attachment = folder / ("%s.pdf" % slug)
        if not args.send:
            print("[dry run] %s -> %s | %s | attachment=%s" % (slug, to, subject, attachment.exists()))
            continue
        password = read_env_value(sender["password_key"], sender["password_file"])
        msg = EmailMessage()
        msg["From"] = "%s <%s>" % (sender.get("from_name", ""), sender["from_address"])
        msg["To"] = to
        msg["Subject"] = subject
        msg["Reply-To"] = sender.get("reply_to", sender["from_address"])
        msg["List-Unsubscribe"] = "<mailto:%s?subject=unsubscribe>" % sender["from_address"]
        msg.set_content(body)
        if attachment.exists():
            msg.add_attachment(attachment.read_bytes(), maintype="application", subtype="pdf",
                               filename=attachment.name)
        status, detail = "sent", ""
        try:
            with smtplib.SMTP(sender["smtp_host"], sender["smtp_port"], timeout=60) as server:
                server.starttls(context=ssl.create_default_context())
                server.login(sender["smtp_user"], password)
                server.send_message(msg)
            sent += 1
            outreach_ledger.record(to, slug, run_id, "sent")
        except Exception as exc:
            status, detail = "error", str(exc)[:300]
        rows_out = read_csv(log_path) if log_path.exists() else []
        rows_out.append({"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "run_id": run_id, "slug": slug, "recipient": to,
                         "subject": subject, "status": status, "detail": detail})
        write_csv(log_path, rows_out, ["timestamp", "run_id", "slug", "recipient", "subject", "status", "detail"])
        print("%s %s -> %s %s" % (status, slug, to, detail))
    if args.send:
        print("sent %d; log: %s" % (sent, log_path))
    return 0


def cmd_verify_contacts(box, args):
    sys.path.insert(0, str(SKILL_DIR / "scripts"))
    import probe
    rows = read_csv(STATE / "prospects.csv")
    seen = {}
    for r in rows:
        addr = (r.get("contact") or "").strip().lower()
        if addr and "@" in addr and addr not in seen:
            seen[addr] = r["slug"]
    if not seen:
        sys.exit("STOP: no contact addresses in state/prospects.csv")
    print("verifying %d addresses from this Windows machine (port 25, IPv6 first)" % len(seen))
    out = probe.verify_many(list(seen.keys()), CONFIG / "verify.json", limit=args.limit, verbose=not args.quiet)
    out_path = STATE / "verify.csv"
    write_csv(out_path, out, ["address", "verdict", "code", "detail", "probed_at"])
    keep = [r for r in out if r["verdict"] in ("OK",)]
    print("verdicts: " + ", ".join("%s=%d" % (v, sum(1 for r in out if r["verdict"] == v))
                                  for v in sorted({r["verdict"] for r in out})))
    print("sendable now: %d of %d (UNKNOWN is not dead; suppression is separate)" % (len(keep), len(out)))
    return 0


def cmd_requests(box, args):
    import imaplib
    sender = load_json(CONFIG / "sender.json")
    offer = load_json(CONFIG / "offer.json")
    password = read_env_value(sender["password_key"], sender["password_file"])
    processed_path = STATE / "requests_processed.csv"
    processed = {r["key"] for r in read_csv(processed_path)} if processed_path.exists() else set()
    imap = imaplib.IMAP4_SSL("imap.ionos.com", 993)
    imap.login(sender["smtp_user"], password)
    imap.select("INBOX")
    typ, data = imap.uid("SEARCH", None, 'SUBJECT', '"New Contact Form:"', 'SINCE', args.since)
    incoming = []
    for uid in (data[0].split() if typ == "OK" else []):
        typ, msg_data = imap.uid("FETCH", uid, "(RFC822)")
        if typ != "OK":
            continue
        import email
        msg = email.message_from_bytes(msg_data[0][1])
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body += part.get_payload(decode=True).decode("utf-8", "replace")
        else:
            body = msg.get_payload(decode=True).decode("utf-8", "replace")
        if "Revenue path check request." not in body:
            continue
        name = re.search(r"Name:\s*(.+)", body)
        addr = re.search(r"Email:\s*(\S+)", body)
        site = re.search(r"Website:\s*(\S+)", body)
        when = msg.get("Date", "")
        if not (addr and site):
            continue
        key = "%s|%s|%s" % (addr.group(1).lower(), site.group(1).lower(), when)
        if key in processed:
            continue
        incoming.append({"business_name": (name.group(1).strip() if name else ""),
                         "website": site.group(1).strip(), "email": addr.group(1).strip(),
                         "received": when, "key": key})
    imap.logout()
    if incoming:
        write_csv(STATE / "requests_incoming.csv", incoming,
                  ["business_name", "website", "email", "received", "key"])
    print("%d new free-check requests -> %s" % (len(incoming), STATE / "requests_incoming.csv"))
    return 0


def cmd_retest(box, args):
    rows = [{k: r.get(k, "") for k in PATH_ORDER} for r in cmd_first_run_rows(args.run)]
    row = next((r for r in rows if r["slug"] == args.slug), None)
    if not row:
        sys.exit("STOP: %s is not in that run" % args.slug)
    original = next(r for r in cmd_first_run_rows(args.run) if r["slug"] == args.slug)
    run_id, run = start_run(box, [row], "retest")
    poll_run(box, run_id, run)
    dest = pull_run(box, run_id, with_evidence=True)
    new = next((r for r in read_csv(dest / "results.csv") if r["slug"] == args.slug), None)
    old_codes = {c.strip() for c in (original.get("defect_codes") or "").split(";") if c.strip()}
    new_codes = {c.strip() for c in (new.get("defect_codes") or "").split(";") if c.strip()} if new else {"SCAN_FAILED"}
    gone = old_codes - new_codes
    lines = ["# Before and after - %s" % original["business_name"], "",
             "Tested URL: %s" % original["revenue_path_url"], "",
             "Original: measured %s, codes: %s" % (original.get("measured_at"), ", ".join(sorted(old_codes)) or "none"),
             "Retest:   measured %s, codes: %s" % (new.get("measured_at") if new else "not recorded",
                                                  ", ".join(sorted(new_codes)) or "none"),
             "", "Observed on %s: %s. Observed on %s: %s." % (
                 original.get("measured_at"), ", ".join(sorted(old_codes)) or "no defect",
                 new.get("measured_at") if new else "the retest", ", ".join(sorted(new_codes)) or "no defect"),
             "", "Original screenshot: %s" % (OUT / "runs" / args.run / "evidence" / args.slug / "desktop.png"),
             "Retest screenshot:   %s" % (dest / "evidence" / args.slug / "desktop.png"),
             "", "Gone: %s" % (", ".join(sorted(gone)) or "nothing"),
             "New on the retest: %s" % (", ".join(sorted(new_codes - old_codes)) or "nothing")]
    path = OUT / "runs" / run_id / "before_after.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


def cmd_changesheet(box, args):
    table = load_json(CONFIG / "defect_table.json")["codes"]
    rows = cmd_first_run_rows(args.run)
    row = next((r for r in rows if r["slug"] == args.slug), None)
    if not row:
        sys.exit("STOP: %s is not in that run" % args.slug)
    run_id = args.run or "latest"
    evidence = OUT / "runs" / run_id / "evidence" / args.slug
    dom = json.loads((evidence / "dom.json").read_text(encoding="utf-8")) if (evidence / "dom.json").exists() else {"passes": {}}
    lines = ["# Exact change sheet - %s" % row["business_name"], "",
             "Tested URL: %s" % row["revenue_path_url"],
             "Measured: %s" % row.get("measured_at"), ""]
    for code in [c.strip() for c in (row.get("defect_codes") or "").split(";") if c.strip()]:
        entry = table.get(code) or {}
        measured = ""
        for pass_name, rec in (dom.get("passes") or {}).items():
            if code == "BAD_TEL_LINK" and rec.get("tel_bad"):
                measured = "tel:%s (%s)" % (", tel:".join(rec["tel_bad"]), pass_name)
            if code == "FORM_NOT_FOUND" and rec.get("form_count") == 0:
                measured = "0 forms (%s)" % pass_name
            if code == "WIDGET_NOT_RENDERED" and rec.get("widget_count") == 0:
                measured = "0 booking widgets (%s)" % pass_name
        lines += ["## %s" % code, "", "What was measured: %s" % (measured or row.get("notes", "")), "",
                  "Exact change: %s" % (entry.get("proposed_fix") or ""), ""]
    lines += ["## After the change", "",
              "Tell me it is done and the same check runs again on the same URL. You get the before and after sheet."]
    path = OUT / "runs" / run_id / ("change_sheet-%s.md" % args.slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote %s" % path)
    return 0


def cmd_check_site(box, args):
    """The free-check path: find the revenue path on one site, scan it, render the
    sheet if and only if a measured failure exists."""
    box.ensure_running()
    url = args.url.strip()
    rc, out, err = box.exec(box_cd(
        "python3 enrich.py path --url %s --name %s" % (shlex.quote(url), shlex.quote(args.name))),
        timeout=300, check=False)
    line = (out or "").strip().splitlines()[-1] if (out or "").strip() else ""
    if not line.startswith("{"):
        sys.exit("STOP: enrich could not read that site\n%s\n%s" % (out[-800:], err[-800:]))
    row = json.loads(line)
    if not row.get("revenue_path_url"):
        print("No booking or contact path was found on %s, so there is nothing to scan." % url)
        return 2
    if args.email and not row.get("contact"):
        row["contact"] = args.email
    run_id, run = start_run(box, [row], "check")
    poll_run(box, run_id, run)
    dest = pull_run(box, run_id)
    result = next((r for r in read_csv(dest / "results.csv")), None)
    if not result:
        sys.exit("STOP: no result row was written for %s" % url)
    qualified = (result.get("qualified") or "").lower() == "true"
    print("path: %s" % row["revenue_path_url"])
    print("expected: %s" % row["expected"])
    print("codes: %s (%s)" % (result["defect_codes"] or "none", result["severity"] or "-"))
    if not qualified:
        print("No measured failure on this path. Nothing qualified.")
        return 0
    box.exec(box_cd("python3 revenue_path_findings.py --run-dir %s --config ../config" % run),
             timeout=600, check=False)
    sheets = OUT / "runs" / run_id / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)
    for entry in box.list_dir("%s/sheets" % run):
        if entry.get("type") == "file" and entry["name"].endswith(".pdf"):
            box.download_binary("%s/sheets/%s" % (run, entry["name"]), str(sheets / entry["name"]))
    print("sheet: %s" % sheets)
    return 0


def cmd_mirror(box, args):
    """Keep the Fifi copy of the code identical to this one. SKILL.md files stay
    separate on purpose: one is the maintainer's, one is the operator's."""
    target = Path(args.to) if args.to else Path(
        r"C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\revenue-path-rescue")
    if not target.parent.exists():
        sys.exit("STOP: %s does not exist" % target.parent)
    copied = 0
    for rel in ("scripts", "config", "box", "website"):
        src_root = SKILL_DIR / rel
        dst_root = target / rel
        for path in src_root.rglob("*"):
            if path.is_file() and "__pycache__" not in str(path):
                dst = dst_root / path.relative_to(src_root)
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(path.read_bytes())
                copied += 1
    # Fifi's cron jobs run their scripts from <profile>/scripts/, one level above
    # the mirrored skill tree, so this file is copied on its own or it drifts.
    nightly = SKILL_DIR / "scripts" / "rpr_nightly_scan.py"
    if nightly.exists():
        dst = target.parent.parent / "scripts" / nightly.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(nightly.read_bytes())
        copied += 1
    print("mirrored %d files to %s" % (copied, target))
    return 0


def cmd_perf(box, args):
    """Every number is computed from files on this machine, never from memory."""
    runs = sorted([p for p in (OUT / "runs").iterdir() if (p / "results.csv").exists()]) \
        if (OUT / "runs").exists() else []
    if not runs:
        sys.exit("STOP: no runs pulled locally yet")
    csv_path = STATE / "performance.csv"
    header = ["run", "rows", "qualified", "qualified_rate", "high",
              "medium", "scan_failed", "sheets", "packets", "sent", "send_errors"]
    existing = {r["run"]: r for r in read_csv(csv_path)}
    for run in runs:
        name = run.name
        if name.startswith(("check-", "retest-", "confirm-")):
            continue
        rows = read_csv(run / "results.csv")
        qualified = [r for r in rows if (r.get("qualified") or "").lower() == "true"]
        sheets = len(list((run / "sheets").glob("*.pdf"))) if (run / "sheets").exists() else 0
        outreach = run / "outreach"
        packets = len([p for p in outreach.iterdir() if p.is_dir()]) if outreach.exists() else 0
        send_rows = read_csv(run / "send_log.csv") if (run / "send_log.csv").exists() else []
        stage_rows = read_csv(run / "stage_log.csv") if (run / "stage_log.csv").exists() else []
        sent = sum(1 for r in send_rows if (r.get("status") or "") == "sent")
        send_errors = sum(1 for r in send_rows if (r.get("status") or "") == "error")
        if stage_rows:
            latest = {}
            for r in stage_rows:
                slug = (r.get("slug") or "").strip()
                if slug:
                    latest[slug] = r.get("status") or ""
            sent = max(sent, sum(1 for s in latest.values() if s == "staged"))
            send_errors = max(send_errors, sum(1 for s in latest.values() if s == "error"))
        existing[name] = {
            "run": name, "rows": len(rows), "qualified": len(qualified),
            "qualified_rate": ("%.1f%%" % (100.0 * len(qualified) / len(rows))) if rows else "",
            "high": sum(1 for r in qualified if (r.get("severity") or "") == "high"),
            "medium": sum(1 for r in qualified if (r.get("severity") or "") == "medium"),
            "scan_failed": sum(1 for r in rows if (r.get("defect_codes") or "") == "SCAN_FAILED"),
            "sheets": sheets, "packets": packets,
            "sent": sent,
            "send_errors": send_errors,
        }
    rows_out = [existing[k] for k in sorted(existing)]
    write_csv(csv_path, rows_out, header)
    print("%-26s %5s %5s %7s %5s %6s %6s %6s %7s %5s %5s" % (
        "run", "rows", "qual", "rate", "high", "medium", "failed", "sheets", "packets", "sent", "errors"))
    for r in rows_out:
        print("%-26s %5s %5s %7s %5s %6s %6s %6s %7s %5s %5s" % (
            r["run"], r["rows"], r["qualified"], r["qualified_rate"], r["high"], r["medium"],
            r["scan_failed"], r["sheets"], r["packets"], r["sent"], r["send_errors"]))
    print("\nwritten to %s" % csv_path)
    return 0


def cmd_doctor(box, args):
    print("python: %s" % sys.version.split()[0])
    try:
        read_key()
        print("key: parsed OK (value never printed)")
    except SystemExit as exc:
        print("key: %s" % exc)
    try:
        m = box.machine()
        print("box: %s state=%s" % (m.get("name"), m.get("state")))
    except SystemExit as exc:
        print("box: %s" % exc)
    offer = load_json(CONFIG / "offer.json")
    print("repair_price: %s %s" % (offer["repair_price"], offer["currency"]))
    platforms = load_json(CONFIG / "platforms.json")["platforms"]
    verified = [k for k, v in platforms.items() if v.get("verified") is True]
    print("platforms verified: %s" % (verified or "none (widget checks cannot fire until one is checked)"))
    print("payment_link: %s" % (offer.get("payment_link") or "NOT SET"))
    print("data root: %s" % LOCAL_ROOT)
    return 0


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Revenue Path Rescue driver")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("push")
    sub.add_parser("selftest")
    c = sub.add_parser("collect")
    c.add_argument("--metro", default=None)
    c.add_argument("--category", default=None)
    sub.add_parser("enrich")
    s = sub.add_parser("scan")
    s.add_argument("--target-qualified", type=int, default=20)
    s.add_argument("--batch-size", type=int, default=50)
    sub.add_parser("status")
    p = sub.add_parser("pull")
    p.add_argument("--run", required=True)
    p.add_argument("--evidence", action="store_true")
    f = sub.add_parser("findings")
    f.add_argument("--run", required=True)
    cf = sub.add_parser("confirm")
    cf.add_argument("--run", default=None)
    po = sub.add_parser("prepare-outreach")
    po.add_argument("--run", default=None)
    so = sub.add_parser("send-outreach")
    so.add_argument("--run", default=None)
    so.add_argument("--send", action="store_true")
    so.add_argument("--limit", type=int, default=0)
    vc = sub.add_parser("verify-contacts")
    vc.add_argument("--limit", type=int, default=0)
    vc.add_argument("--quiet", action="store_true")
    rq = sub.add_parser("requests")
    rq.add_argument("--since", default="01-Jan-2026")
    rt = sub.add_parser("retest")
    rt.add_argument("--slug", required=True)
    rt.add_argument("--run", required=True)
    cs = sub.add_parser("changesheet")
    cs.add_argument("--slug", required=True)
    cs.add_argument("--run", default=None)
    sub.add_parser("doctor")
    cs_site = sub.add_parser("check-site")
    cs_site.add_argument("--url", required=True)
    cs_site.add_argument("--name", default="Requested site")
    cs_site.add_argument("--email", default="")
    ms = sub.add_parser("mirror")
    ms.add_argument("--to", default=None)
    sub.add_parser("perf")

    args = ap.parse_args()
    if args.cmd in ("collect",) and (not args.metro or not args.category):
        query = load_json(CONFIG / "query.json")
        args.metro = args.metro or query.get("default_metro")
        if not args.category:
            sys.exit("STOP: --category is required (see config/categories.csv)")
    STATE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    box = Box()
    handler = {
        "push": cmd_push, "selftest": cmd_selftest, "collect": cmd_collect, "enrich": cmd_enrich,
        "scan": cmd_scan, "status": cmd_status, "pull": cmd_pull, "findings": cmd_findings,
        "confirm": cmd_confirm, "prepare-outreach": cmd_prepare_outreach,
        "send-outreach": cmd_send_outreach, "verify-contacts": cmd_verify_contacts,
        "requests": cmd_requests, "retest": cmd_retest, "changesheet": cmd_changesheet,
        "check-site": cmd_check_site, "mirror": cmd_mirror, "perf": cmd_perf, "doctor": cmd_doctor,
    }[args.cmd]
    return handler(box, args)


if __name__ == "__main__":
    sys.exit(main())
