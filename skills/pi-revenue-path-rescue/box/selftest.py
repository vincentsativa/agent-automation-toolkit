"""Fixture suite. Proves the scanner and the sheet renderer before any real site
is opened. Prints PASS/FAIL per fixture and exits non-zero if anything fails.

Nothing in here touches a third-party site: every page is served from this
process on 127.0.0.1.
"""
import csv
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, "fixtures")
CONFIG = os.path.join(HERE, "..", "config")
RESULTS = []


def record(ok, name, detail=""):
    RESULTS.append((ok, name, detail))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  -- " + detail) if detail else ""), flush=True)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def make_handler(root):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=root, **kw)

        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.startswith("/slow.js"):
                time.sleep(6)
                body = b"window.__slow=true;"
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/test-platform/booking.js"):
                body = b"console.error('booking provider unreachable');"
                self.send_response(500)
                self.send_header("Content-Type", "application/javascript")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/missing-booking-page"):
                body = open(os.path.join(root, "broken_path_http_error.html"), "rb").read()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/favicon.ico"):
                self.send_response(204)
                self.end_headers()
                return
            return super().do_GET()
    return Handler


def fixture_rows(base):
    return [
        # slug, url, expected, expected_codes
        ("fx-broken-widget", base + "/broken_widget.html", "widget", {"WIDGET_NOT_RENDERED"}),
        ("fx-broken-path", base + "/missing-booking-page", "form", {"PATH_HTTP_ERROR"}),
        ("fx-broken-request", base + "/broken_request.html", "widget", {"REQUIRED_REQUEST_FAILED"}),
        ("fx-broken-form", base + "/broken_form.html", "form", {"FORM_NOT_FOUND"}),
        ("fx-broken-tel", base + "/broken_tel.html", "form", {"BAD_TEL_LINK"}),
        ("fx-good-widget", base + "/good_widget.html", "widget", set()),
        ("fx-good-form", base + "/good_form.html", "form", set()),
        ("fx-good-two-layouts", base + "/good_form_desktop_mobile.html", "form", set()),
        ("fx-good-tel-variants", base + "/good_tel_variants.html", "form", set()),
        ("fx-good-slow", base + "/good_page_slow.html", "form", set()),
        ("fx-unreachable", "http://127.0.0.1:9/nothing", "form", {"SCAN_FAILED"}),
    ]


def write_input(path, rows):
    header = ["business_name", "website", "revenue_path_url", "platform", "contact",
              "expected", "cms", "contact_source", "slug", "osm_id"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        for i, (slug, url, expected, _codes) in enumerate(rows):
            w.writerow({"business_name": "Fixture %s" % slug, "website": url,
                        "revenue_path_url": url, "platform": "", "contact": "fixture@example.com",
                        "expected": expected, "cms": "other", "contact_source": "fixture",
                        "slug": slug, "osm_id": str(i)})


def read_results(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    port = free_port()
    stage = tempfile.mkdtemp(prefix="rpr-fixtures-")
    for name in os.listdir(FIXTURES):
        shutil.copy(os.path.join(FIXTURES, name), os.path.join(stage, name))
    req_path = os.path.join(stage, "broken_request.html")
    with open(req_path, "r", encoding="utf-8") as fh:
        body = fh.read().replace("__PORT__", str(port))
    with open(req_path, "w", encoding="utf-8") as fh:
        fh.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(stage))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    run_dir = tempfile.mkdtemp(prefix="rpr-run-")
    rows = fixture_rows("http://127.0.0.1:%d" % port)
    input_path = os.path.join(run_dir, "input.csv")
    write_input(input_path, rows)

    print("fixture server on 127.0.0.1:%d, run dir %s" % (port, run_dir), flush=True)
    started = time.time()
    proc = subprocess.run([sys.executable, os.path.join(HERE, "runner.py"),
                           "--run-dir", run_dir, "--input", input_path,
                           "--workers", "3",
                           "--platforms", os.path.join(CONFIG, "platforms-test.json")],
                          capture_output=True, text=True, timeout=600)
    elapsed = time.time() - started
    tail = "\n".join((proc.stdout or "").splitlines()[-6:])
    print(tail, flush=True)
    record(proc.returncode == 0, "AT0 runner finished", "exit %s in %.1fs" % (proc.returncode, elapsed))

    results_path = os.path.join(run_dir, "results.csv")
    if not (os.path.exists(results_path) and os.path.getsize(results_path) > 0):
        record(False, "AT4 results.csv exists", "no results file: %s" % (proc.stderr or "")[-300:])
        return finish(server)

    with open(results_path, newline="", encoding="utf-8") as fh:
        header = next(csv.reader(fh))
    expected_header = ["qualified", "defect_codes", "severity", "evidence_path", "measured_at", "notes"]
    record(header[:6] == expected_header, "AT4 results.csv column order", str(header[:6]))

    got = {}
    with open(results_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            got[row["slug"]] = row

    all_ok = True
    for slug, _url, _expected, want in rows:
        row = got.get(slug)
        if not row:
            record(False, "AT1 %s" % slug, "no row written")
            all_ok = False
            continue
        codes = {c.strip() for c in (row["defect_codes"] or "").split(";") if c.strip()}
        ok = codes == want
        all_ok = all_ok and ok
        record(ok, "AT1 %s" % slug, "want %s got %s" % (sorted(want) or "none", sorted(codes) or "none"))
        if want == {"SCAN_FAILED"} and row["qualified"].lower() == "true":
            record(False, "AT2 %s not qualified" % slug, row["qualified"])
            all_ok = False
        try:
            note = [n for n in row["notes"].split("|") if "runner_elapsed=" in n][-1]
            secs = float(note.split("runner_elapsed=")[1].split("s")[0])
            ok = secs <= 50.0
            all_ok = all_ok and ok
            record(ok, "AT3 %s within 45s+5s" % slug, "%.2fs" % secs)
        except Exception:
            record(False, "AT3 %s timing recorded" % slug, "no runner_elapsed in notes")
            all_ok = False

    # ---- sheet renderer: price from one field, and the print rule blocks without evidence
    sys.path.insert(0, HERE)
    import revenue_path_findings as rpf

    defect_table = json.load(open(os.path.join(CONFIG, "defect_table.json"), encoding="utf-8"))
    offer = json.load(open(os.path.join(CONFIG, "offer.json"), encoding="utf-8"))
    target = None
    for slug in ("fx-broken-form", "fx-broken-tel", "fx-broken-widget"):
        if slug in got:
            target = slug
            break
    if target:
        row = got[target]
        ev = os.path.join(run_dir, "evidence", target)
        net = json.load(open(os.path.join(ev, "network.json"), encoding="utf-8"))
        dom = json.load(open(os.path.join(ev, "dom.json"), encoding="utf-8"))
        shot_map = {}
        for code in [c.strip() for c in row["defect_codes"].split(";") if c.strip()]:
            for p in rpf.passes_carrying(code, net, dom):
                shot_map[(p, code)] = os.path.join(ev, "%s.png" % p)
        html_a = rpf.build_html(row, net, dom, defect_table, offer, shot_map)
        offer_b = dict(offer, repair_price=111)
        html_b = rpf.build_html(row, net, dom, defect_table, offer_b, shot_map)
        record(str(offer["repair_price"]) in html_a and "111" in html_b,
               "AT10 price comes from offer.json only",
               "A has %s, B has 111" % offer["repair_price"])

        ok, missing = rpf.check_row(row, defect_table, ev, net, dom)
        record(ok, "AT5 print rule passes with evidence", str(missing))
        os.remove(os.path.join(ev, "desktop.png"))
        dom2 = json.loads(json.dumps(dom))
        ok2, missing2 = rpf.check_row(row, defect_table, ev, net, dom2)
        record((not ok2) and any("screenshot" in m for m in missing2),
               "AT6 print rule blocks after one evidence file is deleted", str(missing2))

        sheet_proc = subprocess.run([sys.executable, os.path.join(HERE, "revenue_path_findings.py"),
                                     "--run-dir", run_dir],
                                    capture_output=True, text=True, timeout=300)
        sheets = os.path.join(run_dir, "sheets")
        pdfs = [f for f in os.listdir(sheets) if f.endswith(".pdf")] if os.path.isdir(sheets) else []
        record(len(pdfs) >= 1, "AT5 sheet written as PDF", "%d pdf, %s" % (
            len(pdfs), (sheet_proc.stdout or "").strip().splitlines()[-1] if sheet_proc.stdout else ""))
        blocked = os.path.join(sheets, "SHEET_BLOCKED.log")
        blocked_ok = os.path.exists(blocked) and target in open(blocked, encoding="utf-8").read()
        record(blocked_ok, "AT6 SHEET_BLOCKED logged for the unproven row",
               blocked if blocked_ok else "no SHEET_BLOCKED line for %s" % target)

    smtp = []
    for name in os.listdir(HERE):
        if name.endswith(".py") and name != "selftest.py":
            text = open(os.path.join(HERE, name), encoding="utf-8", errors="ignore").read()
            if "smtplib" in text or "sendmail" in text:
                smtp.append(name)
    record(not smtp, "AT9 no mail transport inside box code", ",".join(smtp))

    # ---- AT7: kill the runner mid-batch, restart it, nothing scanned twice, nothing lost
    kill_dir = tempfile.mkdtemp(prefix="rpr-kill-")
    kill_input = os.path.join(kill_dir, "input.csv")
    write_input(kill_input, rows)
    cmd = [sys.executable, os.path.join(HERE, "runner.py"), "--run-dir", kill_dir,
           "--input", kill_input, "--workers", "3",
           "--platforms", os.path.join(CONFIG, "platforms-test.json")]
    first = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
    time.sleep(7)
    try:
        os.killpg(os.getpgid(first.pid), 9)
    except Exception:
        first.kill()
    first.wait(timeout=30)
    partial = read_results(os.path.join(kill_dir, "results.csv"))
    second_run = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    final = read_results(os.path.join(kill_dir, "results.csv"))
    slugs = [r.get("slug") for r in final]
    done_file = os.path.join(kill_dir, "DONE")
    record(second_run.returncode == 0 and os.path.exists(done_file) and len(slugs) == len(rows)
           and len(set(slugs)) == len(slugs),
           "AT7 kill mid-batch then resume",
           "after kill=%d, final=%d of %d, duplicates=%d, DONE=%s" % (
               len(partial), len(slugs), len(rows), len(slugs) - len(set(slugs)),
               os.path.exists(done_file)))

    return finish(server)


def finish(server):
    server.shutdown()
    failed = [r for r in RESULTS if not r[0]]
    print("\n%d checks, %d failed" % (len(RESULTS), len(failed)), flush=True)
    if failed:
        print("\n".join("FAIL  %s  %s" % (r[1], r[2]) for r in failed), flush=True)
        return 1
    print("SELFTEST: PASS", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
